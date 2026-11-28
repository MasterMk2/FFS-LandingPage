"""SVG スパークライン生成ヘルパ (postgres 時系列でもメモリ時系列でも共通)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime as _dt, timedelta as _td

SPARK_WIDTH = 180
SPARK_HEIGHT = 36


@dataclass
class Spark:
    path: str = ""
    area: str = ""
    vmin: float = 0.0
    vmax: float = 0.0
    n: int = 0


def _build_spark(values: list[float], vmin: float, vmax: float) -> Spark:
    if not values:
        return Spark()
    if vmax == vmin:
        vmin -= 0.5
        vmax += 0.5
    n = len(values)
    step = SPARK_WIDTH / max(n - 1, 1)
    coords: list[tuple[float, float]] = []
    for i, v in enumerate(values):
        x = i * step
        y = SPARK_HEIGHT - (v - vmin) / (vmax - vmin) * SPARK_HEIGHT
        coords.append((x, y))
    if len(coords) == 1:
        x, y = coords[0]
        path = f"M {x:.1f} {y:.1f} L {x + 0.1:.1f} {y:.1f}"
    else:
        path = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in coords)
    area = (
        f"{path} "
        f"L {coords[-1][0]:.1f} {SPARK_HEIGHT} "
        f"L {coords[0][0]:.1f} {SPARK_HEIGHT} Z"
    )
    return Spark(path=path, area=area, vmin=vmin, vmax=vmax, n=n)


def sparkline(values: list[float]) -> Spark:
    if not values:
        return Spark()
    return _build_spark(values, min(values), max(values))


HR_CHART_W = 720
HR_CHART_H = 80
_HR_DISPLAY_MIN = 40
_HR_DISPLAY_MAX = 170


@dataclass
class HrChart:
    hr_path: str = ""
    sleep_rects: list = field(default_factory=list)  # [{x, w}]
    day_markers: list = field(default_factory=list)  # [{x, label}]
    vmin: float = 0.0
    vmax: float = 0.0
    points: int = 0


def build_hr_chart(
    hr_points: list,       # [(datetime, float)] — ダウンサンプル済み
    sleep_periods: list,   # [(datetime, datetime)]
    window_start: _dt,
    window_end: _dt,
    gap_minutes: float = 15,  # この間隔超で線を分断 (欠測 = 外し時)。
) -> HrChart:
    """任意ウィンドウの HR + 睡眠帯を SVG パスデータに変換する
    (7 日 / 直近 24h など window_start〜window_end で汎用化)。

    gap_minutes はダウンサンプル間隔より十分大きく取ること。等しいと
    実データ間隔が僅かに超えるたびに線が分断され断片化する。"""
    total_secs = (window_end - window_start).total_seconds()
    if total_secs <= 0 or not hr_points:
        return HrChart()

    def ts_x(dt: _dt) -> float:
        return (dt - window_start).total_seconds() / total_secs * HR_CHART_W

    def hr_y(v: float) -> float:
        v = max(_HR_DISPLAY_MIN, min(_HR_DISPLAY_MAX, v))
        return HR_CHART_H - (v - _HR_DISPLAY_MIN) / (_HR_DISPLAY_MAX - _HR_DISPLAY_MIN) * HR_CHART_H

    # ウィンドウ内データを時刻順で SVG パスに変換 (ギャップ > gap_minutes は M でリセット)
    filtered = [(dt, v) for dt, v in hr_points if window_start <= dt <= window_end]
    if not filtered:
        return HrChart()

    gap = _td(minutes=gap_minutes)
    path_parts: list[str] = []
    prev_dt: _dt | None = None
    for dt, v in filtered:
        x, y = ts_x(dt), hr_y(v)
        if prev_dt is None or (dt - prev_dt) > gap:
            path_parts.append(f"M {x:.1f} {y:.1f}")
        else:
            path_parts.append(f"L {x:.1f} {y:.1f}")
        prev_dt = dt

    # 睡眠帯 (ウィンドウ端でクリップ)
    sleep_rects = []
    for s, e in sleep_periods:
        x1 = max(0.0, ts_x(s))
        x2 = min(float(HR_CHART_W), ts_x(e))
        if x2 > x1:
            sleep_rects.append({"x": round(x1, 1), "w": round(x2 - x1, 1)})

    # 日付区切り線
    day_markers = []
    d_cursor = window_start.date() + _td(days=1)
    tz = window_start.tzinfo
    while True:
        dt_mid = _dt(d_cursor.year, d_cursor.month, d_cursor.day, tzinfo=tz)
        if dt_mid > window_end:
            break
        if dt_mid > window_start:
            day_markers.append({"x": round(ts_x(dt_mid), 1), "label": d_cursor.strftime("%m/%d")})
        d_cursor += _td(days=1)

    values = [v for dt, v in filtered]
    return HrChart(
        hr_path=" ".join(path_parts),
        sleep_rects=sleep_rects,
        day_markers=day_markers,
        vmin=min(values),
        vmax=max(values),
        points=len(filtered),
    )


def sparkline_pair(a: list[float], b: list[float]) -> tuple[Spark, Spark]:
    """RX/TX のように 2 系列を同一 y スケールで比較可能にする。

    それぞれ `sparkline()` すると各系列の max で個別正規化され、RX >> TX の
    ようなケースで小さい側が過大表示される。両系列を合算した vmin/vmax で
    共通正規化し、相対的な大きさを維持する。
    """
    combined = (a or []) + (b or [])
    if not combined:
        return Spark(), Spark()
    vmin, vmax = min(combined), max(combined)
    return _build_spark(a, vmin, vmax), _build_spark(b, vmin, vmax)


# ── 日次ダッシュボード (/panel/health-dashboard) ─────────────────────────────
# 1 日 1 スロットの小さな図。x は日付の並び、値の無い日は None で渡す。
# 縦横同じ比率で拡大縮小する前提 (preserveAspectRatio 既定) で、座標は viewBox の px。

DAY_W = 300
DAY_H = 64
BIG_W = 720
BIG_H = 150
_BAR_MAX_W = 24.0
_LINE_MARGIN = 6.0  # 端の点 (半径 4) が上下で切れないための余白


@dataclass
class DayChart:
    w: int = DAY_W
    h: int = DAY_H
    bars: list = field(default_factory=list)   # [{d, partial}] 棒 (上端だけ丸める)
    path: str = ""                             # 折れ線
    dots: list = field(default_factory=list)   # 前後とつながらない点 [{x, y}]
    end: dict | None = None                    # 最新の点 {x, y}
    slot: float = 0.0                          # 1 日ぶんの幅
    n: int = 0                                 # 値のある日数


def _bar_path(x: float, y: float, w: float, base: float) -> str:
    """上端 (データ側) だけ丸め、基線側は角のままの棒。細い棒は丸めない。"""
    r = min(4.0, w / 2, base - y) if w >= 6 else 0.0
    if r <= 0:
        return f"M {x:.1f} {base:.1f} V {y:.1f} H {x + w:.1f} V {base:.1f} Z"
    return (
        f"M {x:.1f} {base:.1f} V {y + r:.1f} Q {x:.1f} {y:.1f} {x + r:.1f} {y:.1f} "
        f"H {x + w - r:.1f} Q {x + w:.1f} {y:.1f} {x + w:.1f} {y + r:.1f} V {base:.1f} Z"
    )


def _bar_geometry(n: int, w: int) -> tuple[float, float]:
    slot = w / max(n, 1)
    return slot, min(_BAR_MAX_W, max(1.0, slot * 0.72))


def build_day_bars(
    values: list, partial_last: bool = False, w: int = DAY_W, h: int = DAY_H
) -> DayChart:
    """日ごとの合計を 0 起点の棒にする。partial_last は末尾 (今日) が途中値のとき。"""
    present = [v for v in values if v is not None]
    chart = DayChart(w=w, h=h, n=len(present))
    if not values:
        return chart
    slot, bar_w = _bar_geometry(len(values), w)
    chart.slot = slot
    vmax = max(present, default=0.0)
    if vmax <= 0:
        return chart
    scale = (h - 2) / vmax  # 最大の棒の上に 2px 空ける
    last = len(values) - 1
    for i, v in enumerate(values):
        if v is None or v <= 0:
            continue
        bar_h = max(1.0, v * scale)
        x = i * slot + (slot - bar_w) / 2
        chart.bars.append({
            "d": _bar_path(x, h - bar_h, bar_w, float(h)),
            "partial": partial_last and i == last,
        })
    return chart


def build_day_line(
    values: list, connect_gap: int = 3, w: int = DAY_W, h: int = DAY_H
) -> DayChart:
    """日ごとの測定値を折れ線にする。縦軸は値の範囲に合わせる (0 起点にしない)。

    connect_gap 日を超えて空いたところは線を切る。前後とつながらない点は点で描く。
    """
    present = [v for v in values if v is not None]
    chart = DayChart(w=w, h=h, n=len(present))
    if not values:
        return chart
    slot = w / len(values)
    chart.slot = slot
    if not present:
        return chart
    lo, hi = min(present), max(present)
    if hi == lo:
        lo, hi = lo - 1.0, hi + 1.0
    usable = h - 2 * _LINE_MARGIN

    def xy(i: int, v: float) -> tuple[float, float]:
        return i * slot + slot / 2, _LINE_MARGIN + (hi - v) / (hi - lo) * usable

    runs: list[list[tuple[float, float]]] = []
    prev_i: int | None = None
    for i, v in enumerate(values):
        if v is None:
            continue
        if prev_i is None or i - prev_i > connect_gap:
            runs.append([])
        runs[-1].append(xy(i, v))
        prev_i = i

    parts: list[str] = []
    for run in runs:
        if len(run) == 1:
            chart.dots.append({"x": round(run[0][0], 1), "y": round(run[0][1], 1)})
            continue
        parts.append("M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in run))
    chart.path = " ".join(parts)
    ex, ey = runs[-1][-1]
    chart.end = {"x": round(ex, 1), "y": round(ey, 1)}
    return chart


@dataclass
class StackChart:
    w: int = BIG_W
    h: int = BIG_H
    segs: list = field(default_factory=list)   # [{x, y, w, h, k}] k は積む順の番号
    grid: list = field(default_factory=list)   # [{y, label}] 目盛り
    slot: float = 0.0
    vmax: float = 0.0


def build_stage_stack(
    rows: list, step: float, w: int = BIG_W, h: int = BIG_H
) -> StackChart:
    """日ごとの内訳を積み上げ棒にする。rows の各要素は下から積む順の値の list (無い日は None)。

    step は目盛りの間隔 (値と同じ単位)。区切りは枠線でなく 1px の隙間で表す。
    """
    chart = StackChart(w=w, h=h)
    if not rows:
        return chart
    slot, bar_w = _bar_geometry(len(rows), w)
    chart.slot = slot
    totals = [sum(r) for r in rows if r]
    vmax = max(totals, default=0.0)
    if vmax <= 0:
        return chart
    # 上端を目盛りに揃える (最大値のすぐ上の step の倍数)。
    top = step * max(1, -(-vmax // step))
    chart.vmax = top
    scale = (h - 2) / top
    for i, row in enumerate(rows):
        if not row:
            continue
        x = i * slot + (slot - bar_w) / 2
        y = float(h)
        for k, v in enumerate(row):
            if v <= 0:
                continue
            seg_h = v * scale
            y -= seg_h
            gap = 1.0 if seg_h > 2 else 0.0
            chart.segs.append({
                "x": round(x, 1), "y": round(y + gap, 1),
                "w": round(bar_w, 1), "h": round(seg_h - gap, 1), "k": k,
            })
    t = step
    while t <= top:
        chart.grid.append({"y": round(h - t * scale, 1), "v": t})
        t += step
    return chart


@dataclass
class SpanChart:
    w: int = BIG_W
    h: int = BIG_H
    spans: list = field(default_factory=list)  # [{x, y, w, h}] 就寝〜起床の帯
    grid: list = field(default_factory=list)   # [{y, v}] v は時間数 (両端を含む)
    slot: float = 0.0


def build_span_chart(
    spans: list, axis_start: float, axis_end: float, grid_every: float = 3.0,
    w: int = BIG_W, h: int = BIG_H,
) -> SpanChart:
    """日ごとの区間 (時間数の (start, end)。無い日は None) を縦の帯にする。

    上が axis_start、下が axis_end。軸からはみ出す分は端で切る。
    """
    chart = SpanChart(w=w, h=h)
    if not spans or axis_end <= axis_start:
        return chart
    slot, bar_w = _bar_geometry(len(spans), w)
    chart.slot = slot
    scale = h / (axis_end - axis_start)
    for i, span in enumerate(spans):
        if not span:
            continue
        start = max(axis_start, min(axis_end, span[0]))
        end = max(axis_start, min(axis_end, span[1]))
        if end <= start:
            continue
        chart.spans.append({
            "x": round(i * slot + (slot - bar_w) / 2, 1),
            "y": round((start - axis_start) * scale, 1),
            "w": round(bar_w, 1), "h": round(max(1.0, (end - start) * scale), 1),
        })
    t = axis_start
    while t <= axis_end:
        chart.grid.append({"y": round((t - axis_start) * scale, 1), "v": t})
        t += grid_every
    return chart
