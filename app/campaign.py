"""PvPvE キャンペーンの戦況 (/campaign の先頭と Home の 1 行)。

キャンペーンのサーバーが上書きし続ける status.json を読み、表示に使う項目だけを確かめて
取り出す (load・parse)。画面に出す文と図の座標は view が作る。公開してよい項目だけの
ファイルという約束だが、ここでも知らない項目は捨てるので、余計なものが混ざっても画面には出ない。
時刻はすべてエポック秒で届き、日本時間で出す。
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import i18n

STATUS_FILE = Path(os.getenv("CAMPAIGN_STATUS_FILE", "/campaign/status.json"))
# Home のサーバの一覧で、戦況の行を足すサーバーの名前 (DCS の一覧に出る名前)
SERVER_NAME = "FFS Campaign test"

MAX_BYTES = 256 * 1024
MAX_ZONES = 40
MAX_LINKS = 100
MAX_EVENTS = 80
MAX_ROUNDS = 60
NAME_MAX = 40
# 何も起きなくても 60 秒ごとに書かれる。これより古ければ、サーバーが止まっているとみなす
STALE_SECONDS = 180
JST = timezone(timedelta(hours=9))

OWNERS = ("blue", "neutral", "red")
WINNERS = ("blue", "red", "draw", "unjudged")
HOWS = ("victory", "timeout", "admin")
REASONS = ("captured", "lost", "admin", "other")

# 拠点の略図 (viewBox は campaign_panel.html の 360×440)。拠点の id ごとの、印の中心 (x, y) と、
# 印から見た名前の位置 (dx, dy, text-anchor)、名前に使える幅。位置は公開されている緯度経度を
# もとにして、近すぎるトビリシの周りと、名前が重なる所だけ離してある。
MAP_LAYOUT = {
    "minvody": (26, 34, 18, 5, "start", 300),
    "prokhladny": (118, 104, -6, -18, "middle", 180),
    "mozdok": (218, 98, 21, 5, "start", 115),
    "nalchik": (80, 156, 18, 5, "start", 92),
    "malgobek": (212, 150, 18, 5, "start", 126),
    "beslan": (200, 200, 18, 5, "start", 138),
    "stepantsminda": (196, 256, 18, 5, "start", 142),
    "gudauri": (166, 296, -18, 5, "end", 144),
    "pasanauri": (204, 322, 18, 5, "start", 134),
    "mtskheta": (176, 366, -18, 5, "end", 154),
    "tbilisi": (222, 388, 21, 0, "start", 113),
    "soganlug": (190, 420, -18, 5, "end", 168),
    "vaziani": (262, 420, 18, 5, "start", 76),
}


def _int(value: object, low: int, high: int) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return None
    return value


def _count(value: object) -> int | None:
    return _int(value, 0, 9999)


def _epoch(value: object) -> int | None:
    return _int(value, 1_000_000_000, 4_000_000_000)


def _zone_id(value: object) -> str | None:
    return value if isinstance(value, str) and re.fullmatch(r"[a-z0-9_-]{1,32}", value) else None


def _names(raw: object, zone_id: str) -> dict[str, str]:
    """言語ごとの名前。片方しか無ければもう片方で、どちらも無ければ id で補う。"""
    names = {}
    for lang in i18n.LANGS:
        value = raw.get(lang) if isinstance(raw, dict) else None
        if isinstance(value, str) and value.strip():
            # UTF-8 にできない文字 (片割れのサロゲート) が残ると、ページごと 500 になる
            names[lang] = value.strip()[:NAME_MAX].encode("utf-8", "replace").decode("utf-8")
    fallback = next(iter(names.values()), zone_id)
    return {lang: names.get(lang, fallback) for lang in i18n.LANGS}


def _zone(raw: dict) -> dict | None:
    zone_id, owner, points = _zone_id(raw.get("id")), raw.get("owner"), _count(raw.get("points"))
    if zone_id is None or owner not in OWNERS or points is None:
        return None
    return {
        "id": zone_id, "name": _names(raw.get("name"), zone_id), "owner": owner, "points": points,
        "hq": raw.get("hq") is True, "since": _epoch(raw.get("since")),
    }


def _event(raw: dict) -> dict | None:
    at, kind = _epoch(raw.get("t")), raw.get("type")
    if at is None:
        return None
    if kind == "zone":
        zone, was, to, reason = _zone_id(raw.get("zone")), raw.get("from"), raw.get("to"), raw.get("reason")
        if zone is None or was not in OWNERS or to not in OWNERS:
            return None
        return {"t": at, "type": kind, "zone": zone, "was": was, "to": to,
                "reason": reason if reason in REASONS else "other"}
    no, winner = _count(raw.get("round")), raw.get("winner")
    if no is None:
        return None
    if kind == "round_started":
        return {"t": at, "type": kind, "no": no}
    if kind == "round_decided" and winner in WINNERS:
        return {"t": at, "type": kind, "no": no, "winner": winner}
    return None


def _finished_round(raw: dict) -> dict | None:
    no, winner, how = _count(raw.get("no")), raw.get("winner"), raw.get("how")
    if no is None or winner not in WINNERS:
        return None
    return {
        "no": no, "winner": winner, "how": how if how in HOWS else None,
        "blue": _count(raw.get("blue")), "red": _count(raw.get("red")), "ended": _epoch(raw.get("ended")),
    }


def _current_round(raw: dict) -> dict | None:
    if raw.get("state") == "active":
        no = _count(raw.get("no"))
        return None if no is None else {"no": no, "decided": False, "deadline": _epoch(raw.get("deadline"))}
    finished = _finished_round(raw) if raw.get("state") == "decided" else None
    return finished and {**finished, "decided": True, "next": _epoch(raw.get("next"))}


def _rows(raw: object, read, limit: int) -> list[dict]:
    """一覧を 1 行ずつ read で確かめ、形の違う行だけを捨てる。末尾 (新しい側) の limit 行まで。"""
    if not isinstance(raw, list):
        return []
    rows = (read(row) for row in raw[-limit:] if isinstance(row, dict))
    return [row for row in rows if row is not None]


def parse(raw: object) -> dict:
    """status.json の中身から、表示に使う項目を取り出す。骨組みが約束と違えば ValueError。"""
    if not isinstance(raw, dict) or raw.get("schema") != 1 or raw.get("kind") != "fdp-public":
        raise ValueError("campaign status: unknown kind or schema")
    points = raw.get("points") if isinstance(raw.get("points"), dict) else {}
    updated, blue, red = _epoch(raw.get("updated")), _count(points.get("blue")), _count(points.get("red"))
    current = _current_round(raw["round"]) if isinstance(raw.get("round"), dict) else None
    if updated is None or blue is None or red is None or current is None:
        raise ValueError("campaign status: updated, points or round is missing or malformed")
    links = raw.get("links") if isinstance(raw.get("links"), list) else []
    return {
        "updated": updated,
        "test": raw.get("test") is True,
        "round": current,
        "points": {"blue": blue, "red": red},
        "zones": _rows(raw.get("zones"), _zone, MAX_ZONES),
        "links": [pair for pair in links[:MAX_LINKS]
                  if isinstance(pair, list) and len(pair) == 2 and all(_zone_id(z) for z in pair)],
        "events": _rows(raw.get("events"), _event, MAX_EVENTS),
        "rounds": _rows(raw.get("rounds"), _finished_round, MAX_ROUNDS),
    }


def load() -> dict:
    """status.json を読んで確かめる。読めない・書きかけ・形が違うときは例外にする。"""
    with STATUS_FILE.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("campaign status: file too large")
    return parse(json.loads(raw))


# ── 表示 ──

def _ago(at: int, now: int, lang: str) -> str:
    """経過時間。時計のずれで未来になっている時刻は、たった今とみなす。"""
    for key, unit in (("camp_ago_day", 86400), ("camp_ago_hour", 3600), ("camp_ago_min", 60)):
        if now - at >= unit:
            return i18n.t(lang, key).format(n=(now - at) // unit)
    return i18n.t(lang, "camp_ago_now")


def _left(seconds: int, lang: str) -> str:
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    key = "camp_left_hm" if hours else "camp_left_m" if minutes else "camp_left_lt1m"
    return i18n.t(lang, key).format(h=hours, m=minutes)


def _clock(at: int, now: int, lang: str) -> str:
    """日本時間の時刻。今日でなければ日付を付ける。"""
    d = datetime.fromtimestamp(at, JST)
    today = d.date() == datetime.fromtimestamp(now, JST).date()
    if lang == "ja":
        return f"{d.hour}:{d:%M}" if today else f"{d.month}/{d.day} {d.hour}:{d:%M}"
    return f"{d:%H:%M}" if today else f"{d:%b} {d.day}, {d:%H:%M}"


def _result(entry: dict, lang: str) -> dict:
    """ラウンドの結果 (勝者と決まり方)。引き分けと判定なしは陣営の印を付けない。"""
    winner, how = entry["winner"], entry["how"]
    return {
        "side": winner if winner in OWNERS else None,
        "result": i18n.t(lang, "camp_result_" + winner),
        "how": i18n.t(lang, "camp_how_" + how) if how else None,
    }


def _event_row(event: dict, names: dict[str, str], lang: str, now: int) -> dict:
    if event["type"] == "zone":
        side = event["to"]
        text = i18n.t(lang, "camp_event_" + event["reason"]).format(
            zone=names.get(event["zone"], event["zone"]),
            was=i18n.t(lang, "camp_side_" + event["was"]), to=i18n.t(lang, "camp_side_" + side),
        )
    elif event["type"] == "round_started":
        side, text = None, i18n.t(lang, "camp_event_started").format(no=event["no"])
    else:
        side = event["winner"] if event["winner"] in OWNERS else None
        text = i18n.t(lang, "camp_event_decided").format(
            no=event["no"], result=i18n.t(lang, "camp_result_" + event["winner"]))
    return {
        "side": side, "text": text, "ago": _ago(event["t"], now, lang), "at": _clock(event["t"], now, lang),
        "iso": datetime.fromtimestamp(event["t"], JST).isoformat(),
    }


def _fit(name: str, width: float) -> str:
    """略図の名前を幅に収まるところで切る (全文は一覧に出る)。文字の幅は 13px のときのおおよそ。"""
    for i, ch in enumerate(name):
        width -= 13 if unicodedata.east_asian_width(ch) in "FWA" else 6.6
        if width < 0:
            return name[:i - 1] + "…"
    return name


def _map(zones: list[dict], links: list[list[str]]) -> dict:
    """略図の線と印。置き場所を知らない拠点は図に出さない (一覧には出る)。"""
    marks = {}
    for zone in zones:
        if zone["id"] in MAP_LAYOUT:
            x, y, dx, dy, anchor, width = MAP_LAYOUT[zone["id"]]
            marks[zone["id"]] = {**zone, "x": x, "y": y, "dx": dx, "dy": dy, "anchor": anchor,
                                 "label": _fit(zone["name"], width)}
    return {
        "lines": [(marks[a], marks[b]) for a, b in links if a in marks and b in marks],
        "marks": list(marks.values()),
    }


def view(data: dict, lang: str, now: int) -> dict:
    """parse の結果を、1 つの言語の表示にする。now はエポック秒。"""
    current, points = data["round"], data["points"]
    stale = now - data["updated"] > STALE_SECONDS
    if current["decided"]:
        state, target = "decided", current["next"]
        headline = _result(current, lang)
    else:
        state, target = "active", current["deadline"]
        lead = points["blue"] - points["red"]
        side = "blue" if lead > 0 else "red" if lead < 0 else None
        headline = {
            "side": side, "how": None,
            "result": i18n.t(lang, "camp_lead").format(side=i18n.t(lang, "camp_side_" + side), n=abs(lead))
                      if side else i18n.t(lang, "camp_tied"),
        }
    clock = None
    if target is not None:
        clock = (i18n.t(lang, f"camp_{state}_left").format(left=_left(target - now, lang))
                 if target > now else i18n.t(lang, f"camp_{state}_over"))
    elif current["decided"] and not stale:
        # 夜 23:45 ごろから朝までの決着では、サーバーは次の時刻を出さず、朝の再起動を待つ。
        # 止まっているサーバーがいつ動くかは分からないので、古いときは何も言わない
        clock = i18n.t(lang, "camp_decided_morning")

    zones = [
        {**z, "name": z["name"][lang], "owner_label": i18n.t(lang, "camp_side_" + z["owner"]),
         "since": _ago(z["since"], now, lang) if z["since"] else None}
        for z in data["zones"]
    ]
    names = {z["id"]: z["name"] for z in zones}
    return {
        **headline,
        "stale": stale,
        "updated_at": _clock(data["updated"], now, lang),
        "updated_ago": _ago(data["updated"], now, lang),
        "test": data["test"],
        "round_no": current["no"],
        "decided": current["decided"],
        "clock": clock,
        "clock_at": _clock(target, now, lang) if target is not None and target > now else None,
        "teams": [
            {"side": side, "label": i18n.t(lang, "camp_side_" + side), "points": points[side],
             "zones": sum(z["owner"] == side for z in zones)}
            for side in ("blue", "red")
        ],
        "zones": zones,
        "map": _map(zones, data["links"]),
        # 新しい順
        "events": [_event_row(e, names, lang, now) for e in reversed(data["events"])],
        "rounds": [
            {**r, **_result(r, lang), "ended": _clock(r["ended"], now, lang) if r["ended"] else None}
            for r in reversed(data["rounds"])
        ],
    }
