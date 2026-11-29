"""本人用ヘルスダッシュボードの表示モデル (GHC の応答 → テンプレートに渡す dict)。

ここでは I/O をしない。ghc.fetch() が返した材料と言語を受け取り、タイル・図・表を組む。

決めごと:
- 日付の窓は GHC が返す「今日」(GHC 側のタイムゾーン) を右端にした days 日。
- 歩数のように 1 日かけて積み上がる値は、今日ぶんを「途中」と明示し、平均・最小・最大
  の計算から外す (途中の値が混ざると実際より低く見える)。
- 窓の中に記録が無い指標は値を出さず、最後に記録のある日だけを添える
  (古い値を今日の値のように見せない)。
- 睡眠時間のタイルは、ステージの図と同じ睡眠セッションから求める。GHC の日次集計は
  セッションが後から更新されたときに古いまま残ることがあり、図と数字が食い違うため。
- 心拍ゾーンの図に積むのは「中程度」以上だけ。「軽い」は安静時を含んで 1 日の大半を
  占めるので、積むとほかが見えなくなる (表には載せる)。今日ぶんが途中であることは
  色の濃淡では示さない (濃淡は負荷の強さに使っている)。見出しの印・吹き出し・表で示す。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time as dtime, timedelta, timezone

from . import charts, i18n

ALLOWED_DAYS = (7, 30, 90)
DEFAULT_DAYS = 30

GROUPS = ("activity", "sleep", "heart", "body")

# GHC が時刻のオフセットを返さなかったときの既定 (持ち主の生活圏)。
_FALLBACK_TZ = timezone(timedelta(hours=9))

# 就寝・起床の図の縦軸は、起きた日の前日 18:00 を 0 とした時間数で持つ。
# 表示する範囲は記録に合わせて 3 時間刻みで決める (最大で前日 12:00〜当日 24:00)。
_SCHEDULE_ORIGIN_HOUR = 18
_SCHEDULE_STEP = 3.0
_SCHEDULE_WIDE_STEP = 6.0       # 範囲がこれより広いときの刻み (3 時間刻みだと目盛りが重なる)
_SCHEDULE_WIDE_SPAN = 18.0
_SCHEDULE_MIN, _SCHEDULE_MAX = -6.0, 30.0
_SCHEDULE_MIN_SPAN = 9.0

# 睡眠ステージ。積む順 (下から) = 深い順。配色もこの順の 1 色相の濃淡。
_STAGE_KEYS = ("deep", "light", "rem", "unstaged", "awake")
_STAGE_OF = {"DEEP": "deep", "LIGHT": "light", "REM": "rem", "AWAKE": "awake"}
_STAGE_GRID_MIN = 120.0  # 目盛りは 2 時間ごと

# 心拍ゾーン (GHC の /api/zones/daily)。図に積む順 (下から) = 負荷の軽い順。
# 配色もこの順の 1 色相の濃淡で、負荷が強いほど地から遠い色。
_ZONE_KEYS = ("moderate", "vigorous", "peak")
_ZONE_TABLE_KEYS = _ZONE_KEYS + ("light",)
_ZONE_OF = {"LIGHT": "light", "MODERATE": "moderate", "VIGOROUS": "vigorous", "PEAK": "peak"}
# 目盛りの刻みの候補 (分)。期間によって上端が数十分にも数時間にもなる。
_ZONE_STEPS = (5.0, 10.0, 15.0, 30.0, 60.0, 120.0, 180.0, 240.0)
_ZONE_MAX_GRID = 5


@dataclass(frozen=True)
class Metric:
    key: str                     # GHC のデータ型キー
    group: str
    agg: str = "avg"             # 日次集計のどの列を読むか ("total" / "avg")
    form: str = "line"           # "bars" (0 起点の合計) / "line" (測定値の推移)
    scale: float = 1.0
    digits: int = 0
    unit: str = ""               # i18n キー hd_unit_<unit> の末尾。空なら単位なし
    fmt: str = "num"             # "num" / "hm" (分 → 時間と分)
    partial_today: bool = False  # 1 日かけて積み上がる (今日ぶんは途中値)
    connect_gap: int = 3         # 折れ線をつなぐ最大の空き日数


METRICS: tuple[Metric, ...] = (
    Metric("steps", "activity", "total", "bars", unit="steps", partial_today=True),
    Metric("distance", "activity", "total", "bars", scale=0.001, digits=1, unit="km",
           partial_today=True),
    Metric("active-energy-burned", "activity", "total", "bars", unit="kcal", partial_today=True),
    Metric("active-minutes", "activity", "total", "bars", unit="min", partial_today=True),
    Metric("exercise", "activity", "total", "bars", unit="min", partial_today=True),
    Metric("sedentary-period", "activity", "total", "bars", fmt="hm", partial_today=True),
    Metric("sleep", "sleep", "total", "bars", fmt="hm"),
    Metric("daily-resting-heart-rate", "heart", unit="bpm"),
    Metric("daily-heart-rate-variability", "heart", unit="ms"),
    Metric("active-zone-minutes", "heart", "total", "bars", unit="min", partial_today=True),
    Metric("daily-vo2-max", "heart", digits=1, unit="vo2"),
    Metric("daily-oxygen-saturation", "body", digits=1, unit="pct"),
    Metric("daily-respiratory-rate", "body", digits=1, unit="brpm"),
    Metric("daily-sleep-temperature-derivations", "body", digits=1, unit="degc"),
    # 体重・体脂肪は毎日は測らないので、空いていても線でつなぐ。
    Metric("weight", "body", digits=1, unit="kg", connect_gap=3650),
    Metric("body-fat", "body", digits=1, unit="pct", connect_gap=3650),
)


def normalize_days(raw: str | None) -> int:
    try:
        days = int(raw or "")
    except ValueError:
        return DEFAULT_DAYS
    return days if days in ALLOWED_DAYS else DEFAULT_DAYS


# --- 整形 ---------------------------------------------------------------------

def _fmt_hm(minutes: float, lang: str) -> str:
    total = int(round(minutes))
    h, m = divmod(total, 60)
    if lang == "ja":
        return f"{h}時間{m:02d}分" if h else f"{m}分"
    return f"{h}h {m:02d}m" if h else f"{m}m"


def _fmt_value(metric: Metric, v: float, lang: str) -> str:
    if metric.fmt == "hm":
        return _fmt_hm(v, lang)
    return f"{v:,.{metric.digits}f}"


def _unit(metric: Metric, lang: str) -> str:
    return i18n.t(lang, "hd_unit_" + metric.unit) if metric.unit else ""


def _with_unit(metric: Metric, v: float, lang: str) -> str:
    unit = _unit(metric, lang)
    text = _fmt_value(metric, v, lang)
    return f"{text} {unit}" if unit else text


_WEEKDAYS = {
    "ja": ("月", "火", "水", "木", "金", "土", "日"),
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
}


def _md(d: date) -> str:
    return f"{d.month}/{d.day}"


def _day_label(d: date, lang: str) -> str:
    wd = _WEEKDAYS["ja" if lang == "ja" else "en"][d.weekday()]
    return f"{_md(d)} ({wd})" if lang == "ja" else f"{_md(d)} {wd}"


def _asof(d: date, today: date, partial: bool, lang: str) -> tuple[str, str]:
    """(表示する文言, 種類)。種類は partial / fresh / stale。"""
    age = (today - d).days
    if age == 0:
        return (i18n.t(lang, "hd_asof_partial"), "partial") if partial else (
            i18n.t(lang, "hd_asof_today"), "fresh")
    if age == 1:
        return i18n.t(lang, "hd_asof_yesterday"), "fresh"
    return _md(d), ("stale" if age > 2 else "fresh")


def _last_record_date(raw: str | None) -> str | None:
    """GHC の latest_time (UTC) を、持ち主の生活圏の日付 (YYYY/M/D) にする。"""
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    d = dt.astimezone(_FALLBACK_TZ).date()
    return f"{d.year}/{d.month}/{d.day}"


def _hits(dates: list[date], slot: float, texts: list[str | None], lang: str) -> list[dict]:
    """日ごとの当たり判定。値の無い日も「記録なし」と答える。"""
    none = i18n.t(lang, "hd_no_record")
    return [
        {"x": round(i * slot, 2), "w": round(slot, 2),
         "d": _day_label(d, lang), "v": texts[i] if texts[i] is not None else none}
        for i, d in enumerate(dates)
    ]


# --- 1 指標のタイル -------------------------------------------------------------

def _tile(metric: Metric, raw: dict, dates: list[date], today: date, lang: str,
          by_date: dict[str, float] | None = None) -> dict:
    """1 指標のタイル。by_date を渡すと、GHC の日次集計の代わりにその値 (日付 → 値) を使う。"""
    if by_date is None:
        by_date = {}
        for row in raw.get("recent") or []:
            v = row.get(metric.agg) if isinstance(row, dict) else None
            if isinstance(v, (int, float)) and not isinstance(v, bool) and row.get("local_date"):
                by_date[str(row["local_date"])] = float(v) * metric.scale
    values = [by_date.get(d.isoformat()) for d in dates]
    idx = [i for i, v in enumerate(values) if v is not None]
    partial_last = bool(metric.partial_today and idx and dates[idx[-1]] == today)

    if metric.form == "bars":
        chart = charts.build_day_bars(values, partial_last=partial_last)
    else:
        chart = charts.build_day_line(values, connect_gap=metric.connect_gap)

    tile = {
        "key": metric.key,
        "group": metric.group,
        "form": metric.form,
        "label": i18n.t(lang, "hd_m_" + metric.key),
        "unit": _unit(metric, lang),
        "value": None,
        "asof": "",
        "asof_kind": "none",
        "note": None,
        "stats": [],
        "chart": chart,
        "values": values,
        "texts": [(_with_unit(metric, v, lang) if v is not None else None) for v in values],
        "plain": [(_fmt_value(metric, v, lang) if v is not None else None) for v in values],
        "x_start": _md(dates[0]),
        "x_end": _md(dates[-1]),
        "partial_last": partial_last,
    }
    tile["hits"] = _hits(dates, chart.slot, tile["texts"], lang)

    if not idx:
        last = _last_record_date(raw.get("latest_time"))
        tile["note"] = (
            i18n.t(lang, "hd_last_record").format(date=last) if last
            else i18n.t(lang, "hd_none_in_range")
        )
        return tile

    latest = idx[-1]
    tile["value"] = _fmt_value(metric, values[latest], lang)
    tile["asof"], tile["asof_kind"] = _asof(dates[latest], today, partial_last, lang)

    complete = [values[i] for i in idx if not (partial_last and i == latest)]
    if len(complete) >= 2:
        tile["stats"] = [
            {"k": i18n.t(lang, "hd_stat_avg"),
             "v": _fmt_value(metric, sum(complete) / len(complete), lang)},
            {"k": i18n.t(lang, "hd_stat_min"), "v": _fmt_value(metric, min(complete), lang)},
            {"k": i18n.t(lang, "hd_stat_max"), "v": _fmt_value(metric, max(complete), lang)},
        ]
    return tile


# --- 睡眠セッション ---------------------------------------------------------------

def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _local_time(raw: str | None, offset: str | None) -> datetime | None:
    """RFC 3339 の時刻と "32400s" 形式のオフセットを、現地時刻にする。"""
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    tz = _FALLBACK_TZ
    if isinstance(offset, str) and offset.endswith("s"):
        try:
            tz = timezone(timedelta(seconds=float(offset[:-1])))
        except ValueError:
            pass
    return dt.astimezone(tz)


def _sleep_by_date(items: list) -> dict[str, dict]:
    """起きた日ごとに、ステージ別の分数と睡眠時間 (どちらも全セッションの合計)、
    本睡眠の就寝・起床をまとめる。"""
    out: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        day = item.get("local_date")
        payload = item.get("payload")
        if not day or not isinstance(payload, dict):
            continue
        entry = out.setdefault(
            str(day), {"stages": dict.fromkeys(_STAGE_KEYS, 0.0), "asleep": 0.0, "main": None}
        )
        summary = payload.get("summary") or {}
        staged = 0.0
        for stage in summary.get("stagesSummary") or []:
            if not isinstance(stage, dict):
                continue
            key = _STAGE_OF.get(str(stage.get("type") or "").upper(), "unstaged")
            minutes = _num(stage.get("minutes"))
            entry["stages"][key] += minutes
            if key != "awake":
                staged += minutes
        # 睡眠時間は GHC が各セッションに付けた代表値 (覚醒を除く分数)。無ければステージの合計。
        value = item.get("value")
        entry["asleep"] += (
            float(value) if isinstance(value, (int, float)) and not isinstance(value, bool)
            else staged
        )

        interval = payload.get("interval") or {}
        bed = _local_time(interval.get("startTime"), interval.get("startUtcOffset"))
        wake = _local_time(interval.get("endTime"), interval.get("endUtcOffset"))
        if bed is None or wake is None or wake <= bed:
            continue
        is_main = bool((payload.get("metadata") or {}).get("mainSleep"))
        cand = (is_main, wake - bed, bed, wake)
        # 本睡眠の印が付いたものを優先し、同じなら長いほうを採る。
        if entry["main"] is None or cand[:2] > entry["main"][:2]:
            entry["main"] = cand
    return out


def _fmt_hours(minutes: float, lang: str) -> str:
    """目盛り用の短い表記 (2 時間刻みなので分は出さない)。"""
    h = int(round(minutes / 60))
    return f"{h}時間" if lang == "ja" else f"{h}h"


def _schedule_axis(spans: list) -> tuple[float, float, float]:
    """就寝・起床の図の縦軸: (上端, 下端, 目盛りの刻み)。記録が収まる範囲にする。

    ふだんは 3 時間刻み。昼寝ぐらいの時間帯まで広がる期間は 6 時間刻みに切り替える。
    """
    present = [s for s in spans if s]
    if not present:
        return 0.0, _SCHEDULE_MIN_SPAN, _SCHEDULE_STEP
    first, last = min(s[0] for s in present), max(s[1] for s in present)

    def bounds(step: float) -> tuple[float, float]:
        return (max(_SCHEDULE_MIN, (first // step) * step),
                min(_SCHEDULE_MAX, -((-last) // step) * step))

    step = _SCHEDULE_STEP
    lo, hi = bounds(step)
    if hi - lo > _SCHEDULE_WIDE_SPAN:
        step = _SCHEDULE_WIDE_STEP
        lo, hi = bounds(step)
    while hi - lo < _SCHEDULE_MIN_SPAN:
        if hi < _SCHEDULE_MAX:
            hi += step
        else:
            lo -= step
    return lo, hi, step


def _sleep_charts(by_date: dict[str, dict], dates: list[date], lang: str) -> dict:
    stage_rows: list = []
    stage_texts: list = []
    spans: list = []
    span_texts: list = []
    table: dict[str, dict] = {}
    for d in dates:
        entry = by_date.get(d.isoformat())
        stages = entry["stages"] if entry else None
        if stages and sum(stages.values()) > 0:
            stage_rows.append([stages[k] for k in _STAGE_KEYS])
            stage_texts.append("\n".join(
                f"{i18n.t(lang, 'hd_stage_' + k)} {_fmt_hm(stages[k], lang)}"
                for k in _STAGE_KEYS if stages[k] > 0
            ))
        else:
            stage_rows.append(None)
            stage_texts.append(None)

        main = entry["main"] if entry else None
        cell = {"stages": stages if stages and sum(stages.values()) > 0 else None,
                "bed": None, "wake": None}
        if main:
            _, _, bed, wake = main
            axis_start = datetime.combine(
                wake.date() - timedelta(days=1), dtime(_SCHEDULE_ORIGIN_HOUR), tzinfo=wake.tzinfo
            )
            spans.append((
                (bed - axis_start).total_seconds() / 3600,
                (wake - axis_start).total_seconds() / 3600,
            ))
            cell["bed"], cell["wake"] = bed.strftime("%H:%M"), wake.strftime("%H:%M")
            span_texts.append(
                i18n.t(lang, "hd_sched_tip").format(bed=cell["bed"], wake=cell["wake"])
            )
        else:
            spans.append(None)
            span_texts.append(None)
        table[d.isoformat()] = cell

    stack = charts.build_stage_stack(stage_rows, _STAGE_GRID_MIN)
    axis_lo, axis_hi, axis_step = _schedule_axis(spans)
    sched = charts.build_span_chart(spans, axis_lo, axis_hi, grid_every=axis_step)
    used = [k for i, k in enumerate(_STAGE_KEYS) if any(r and r[i] > 0 for r in stage_rows)]
    return {
        "stages": {
            "chart": stack,
            "has_data": bool(stack.segs),
            "order": list(_STAGE_KEYS),
            "legend": [{"k": k, "label": i18n.t(lang, "hd_stage_" + k)} for k in used],
            "grid": [{"top": round(g["y"] / stack.h * 100, 2), "label": _fmt_hours(g["v"], lang)}
                     for g in stack.grid],
            "hits": _hits(dates, stack.slot, stage_texts, lang),
        },
        "schedule": {
            "chart": sched,
            "has_data": bool(sched.spans),
            "grid": [{"top": round(g["y"] / sched.h * 100, 2),
                      "label": f"{int(_SCHEDULE_ORIGIN_HOUR + g['v']) % 24}:00"}
                     for g in sched.grid],
            "hits": _hits(dates, sched.slot, span_texts, lang),
        },
        "table": table,
        "stage_keys": used,
    }


# --- 心拍ゾーン -------------------------------------------------------------------

def _zones_by_date(rows: list) -> dict[str, dict[str, float]]:
    """日付 → ゾーン別の分数。GHC が返す知らないキー (UNKNOWN など) は読み飛ばす。"""
    out: dict[str, dict[str, float]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        day, zones = row.get("local_date"), row.get("zones")
        if not day or not isinstance(zones, dict):
            continue
        entry = dict.fromkeys(_ZONE_TABLE_KEYS, 0.0)
        for name, minutes in zones.items():
            key = _ZONE_OF.get(str(name).upper())
            if key and isinstance(minutes, (int, float)) and not isinstance(minutes, bool):
                entry[key] += max(0.0, float(minutes))
        out[str(day)] = entry
    return out


def _zone_step(vmax: float) -> float:
    """目盛りの刻み (分)。目盛りが 5 本以内に収まる、いちばん細かい刻み。"""
    for step in _ZONE_STEPS:
        if vmax <= step * _ZONE_MAX_GRID:
            return step
    return _ZONE_STEPS[-1]


def _fmt_axis_minutes(minutes: float, step: float, lang: str) -> str:
    """ゾーンの図の目盛り。刻みが 1 時間以上なら時間、それ未満なら分で書く。"""
    if step >= 60:
        return _fmt_hours(minutes, lang)
    m = int(round(minutes))
    return f"{m}分" if lang == "ja" else f"{m}m"


def _zone_chart(by_date: dict[str, dict[str, float]], dates: list[date], today: date,
                lang: str) -> dict:
    rows: list = []
    texts: list = []
    table: dict[str, dict | None] = {}
    for d in dates:
        entry = by_date.get(d.isoformat())
        table[d.isoformat()] = entry
        if entry is None:
            rows.append(None)
            texts.append(None)
            continue
        active = [entry[k] for k in _ZONE_KEYS]
        rows.append(active if sum(active) > 0 else None)
        lines = [
            f"{i18n.t(lang, 'hd_zone_' + k)} {_fmt_hm(entry[k], lang)}"
            for k in _ZONE_KEYS if entry[k] > 0
        ] or [i18n.t(lang, "hd_zone_none")]
        if d == today:
            lines.append(i18n.t(lang, "hd_zone_partial"))
        texts.append("\n".join(lines))

    # 上端は図に積むぶん (中程度以上) だけで決める。「軽い」は入れない。
    vmax = max((sum(r) for r in rows if r), default=0.0)
    step = _zone_step(vmax)
    stack = charts.build_stage_stack(rows, step)
    used = [k for i, k in enumerate(_ZONE_KEYS) if any(r and r[i] > 0 for r in rows)]
    return {
        "chart": stack,
        "has_data": bool(stack.segs),
        "order": list(_ZONE_KEYS),
        "legend": [{"k": k, "label": i18n.t(lang, "hd_zone_" + k)} for k in used],
        "grid": [{"top": round(g["y"] / stack.h * 100, 2),
                  "label": _fmt_axis_minutes(g["v"], step, lang)} for g in stack.grid],
        "hits": _hits(dates, stack.slot, texts, lang),
        "table": table,
        "partial_today": by_date.get(today.isoformat()) is not None,
    }


# --- 表 (図と同じ値を、ホバーなしで読める形で) -----------------------------------

def _table(tiles: list[dict], dates: list[date], today: date, lang: str,
           sleep: dict | None = None, zones: dict | None = None) -> dict:
    cols = [t["label"] + (f" ({t['unit']})" if t["unit"] else "") for t in tiles]
    if zones is not None:
        cols += [i18n.t(lang, "hd_zone_" + k) for k in _ZONE_KEYS]
        cols.append(i18n.t(lang, "hd_zone_light"))
    if sleep is not None:
        cols += [i18n.t(lang, "hd_stage_" + k) for k in sleep["stage_keys"]]
        cols += [i18n.t(lang, "hd_col_bed"), i18n.t(lang, "hd_col_wake")]
    rows = []
    has_partial = False
    for i in range(len(dates) - 1, -1, -1):
        d = dates[i]
        cells = []
        for t in tiles:
            v = t["values"][i]
            partial = t["partial_last"] and d == today and v is not None
            has_partial = has_partial or partial
            cells.append({"text": "—" if v is None else t["plain"][i], "partial": partial})
        if zones is not None:
            entry = zones["table"][d.isoformat()]
            partial = entry is not None and d == today
            has_partial = has_partial or partial
            for k in _ZONE_TABLE_KEYS:
                cells.append({"text": _fmt_hm(entry[k], lang) if entry else "—",
                              "partial": partial})
        if sleep is not None:
            cell = sleep["table"][d.isoformat()]
            for k in sleep["stage_keys"]:
                stages = cell["stages"]
                cells.append({"text": _fmt_hm(stages[k], lang) if stages else "—", "partial": False})
            cells.append({"text": cell["bed"] or "—", "partial": False})
            cells.append({"text": cell["wake"] or "—", "partial": False})
        rows.append({"date": _day_label(d, lang), "cells": cells})
    return {"cols": cols, "rows": rows, "has_partial": has_partial}


# --- 入口 ---------------------------------------------------------------------

def build(data: dict, days: int, lang: str) -> dict:
    """ghc.fetch() の結果をテンプレート用の dict にする。"""
    summary = data["summary"]
    today = date.fromisoformat(summary["date"])
    dates = [today - timedelta(days=days - 1 - i) for i in range(days)]
    raw_tiles = {
        t["key"]: t for t in summary.get("tiles") or [] if isinstance(t, dict) and t.get("key")
    }

    sleep_by_date = _sleep_by_date(data.get("sleep") or [])
    asleep = {day: entry["asleep"] for day, entry in sleep_by_date.items() if entry["asleep"] > 0}
    # GHC にゾーンの口が無い版では zones が None (図ごと出さない)。取り損ねは注記にする。
    zone_rows = data.get("zones")
    zones_failed = bool(data.get("zones_failed"))

    groups = []
    for group in GROUPS:
        # GHC が一度も収集していない指標 (summary に出てこない) はタイルごと出さない。
        tiles = [
            _tile(m, raw_tiles[m.key], dates, today, lang,
                  by_date=asleep if m.key == "sleep" else None)
            for m in METRICS if m.group == group and m.key in raw_tiles
        ]
        sleep = _sleep_charts(sleep_by_date, dates, lang) if group == "sleep" else None
        if sleep is not None and not (sleep["stages"]["has_data"] or sleep["schedule"]["has_data"]):
            sleep = None
        zones = None
        if group == "heart" and isinstance(zone_rows, list):
            zones = _zone_chart(_zones_by_date(zone_rows), dates, today, lang)
        failed = group == "heart" and zones_failed
        if not tiles and sleep is None and zones is None and not failed:
            continue
        groups.append({
            "key": group,
            "title": i18n.t(lang, "hd_group_" + group),
            "tiles": tiles,
            "sleep": sleep,
            "zones": zones,
            "zones_failed": failed,
            "table": _table(tiles, dates, today, lang, sleep, zones),
        })

    return {
        "days": days,
        "ranges": [
            {"days": n, "label": i18n.t(lang, "hd_range").format(n=n), "active": n == days}
            for n in ALLOWED_DAYS
        ],
        "period": f"{dates[0].year}/{_md(dates[0])} – {_md(dates[-1])}",
        "x_start": _md(dates[0]),
        "x_end": _md(dates[-1]),
        "groups": groups,
    }
