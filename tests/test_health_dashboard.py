"""本人用ヘルスダッシュボード (/health の枠と /panel/health-dashboard)。

GoogleHealthCollector (GHC) は ghc.TRANSPORT に httpx.MockTransport を差し込んで偽装する
(実通信はしない)。値はすべて合成したもので、実際の記録は使わない。
Secure cookie を通すため base_url は https にする。
"""
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app import auth, charts, ghc, health_dash
from app.main import app

OWNER_ID = "123456789012345678"
OTHER_ID = "999999999999999999"
SECRET = "test-session-secret-0123456789abcdef"
GHC_TOKEN = "GHC-TOKEN-MARKER-0123456789abcdef-7c1d"
UPSTREAM_MARKER = "upstream-detail-4b7e"
BASE = "https://testserver"
TODAY = date(2026, 11, 3)

DASH_MARK = 'id="health-dash"'


def _daily(days: int, fn, skip=()) -> list[dict]:
    rows = []
    for i in range(days):
        d = TODAY - timedelta(days=days - 1 - i)
        if i in skip:
            continue
        v = float(fn(i))
        rows.append({"local_date": d.isoformat(), "n": 1, "total": v, "avg": v, "min": v, "max": v})
    return rows


def _summary(days: int) -> dict:
    last = days - 1
    return {
        "date": TODAY.isoformat(),
        "timezone": "Asia/Tokyo",
        "tiles": [
            # 今日 (途中) は 1,234 歩、それ以外の日は 8,000 歩。
            {"key": "steps", "latest_time": "2026-11-03T02:00:00Z",
             "recent": _daily(days, lambda i: 1234 if i == last else 8000)},
            # 今日ぶんはまだ無い (前日までの測定値)。
            {"key": "daily-resting-heart-rate", "latest_time": "2026-11-01T15:00:00Z",
             "recent": _daily(days, lambda i: 58 + i % 3, skip=(last,))},
            # 窓の外で止まっている指標。
            {"key": "daily-vo2-max", "latest_time": "2026-07-05T15:00:00Z", "recent": []},
            # 日次集計は空 (再計算漏れを模す)。値は睡眠セッションから出る。
            {"key": "sleep", "latest_time": "2026-11-02T16:30:00Z", "recent": []},
            {"key": "weight", "latest_time": "2026-11-02T22:00:00Z",
             "recent": _daily(days, lambda i: 60.0 + i * 0.1, skip=tuple(range(1, last - 1)))},
            # ダッシュボードの対象にしていない型は無視される。
            {"key": "heart-rate", "latest_time": "2026-11-03T02:00:00Z", "recent": []},
        ],
    }


def _sleep_items() -> list[dict]:
    """11/3 に起きた本睡眠 (01:30〜08:00 JST) と、11/2 の段階なしの記録。"""
    return [
        {
            "local_date": "2026-11-03",
            "payload": {
                "interval": {"startTime": "2026-11-02T16:30:00Z", "startUtcOffset": "32400s",
                             "endTime": "2026-11-02T23:00:00Z", "endUtcOffset": "32400s"},
                "metadata": {"mainSleep": True},
                "summary": {"stagesSummary": [
                    {"type": "DEEP", "minutes": "70"}, {"type": "LIGHT", "minutes": "200"},
                    {"type": "REM", "minutes": "90"}, {"type": "AWAKE", "minutes": "30"},
                ]},
            },
        },
        {
            "local_date": "2026-11-02",
            "payload": {
                "interval": {"startTime": "2026-11-01T15:00:00Z", "endTime": "2026-11-01T21:00:00Z"},
                "summary": {"stagesSummary": [{"type": "ASLEEP", "minutes": "330"}]},
            },
        },
    ]


def _zone_days() -> list[dict]:
    """11/1 は中程度とピークあり、11/2 は軽いゾーンだけ、11/3 (今日) は途中で知らないキーつき。"""
    return [
        {"local_date": "2026-11-01",
         "zones": {"LIGHT": 1100.0, "MODERATE": 30.0, "VIGOROUS": 0.0, "PEAK": 2.0}},
        {"local_date": "2026-11-02",
         "zones": {"LIGHT": 1200.0, "MODERATE": 0.0, "VIGOROUS": 0.0, "PEAK": 0.0}},
        {"local_date": "2026-11-03",
         "zones": {"LIGHT": 500.0, "MODERATE": 12.0, "VIGOROUS": 5.0, "PEAK": 0.0,
                   "UNKNOWN": 7.0, "SOMETHING_NEW": 3.0}},
    ]


class FakeGhc:
    """zones=None はゾーンの口を持たない版の GHC (404)。list を渡すとその日次を返す。"""

    def __init__(self, status: int = 200, body=None, zones=None, zones_status: int = 200):
        self.status = status
        self.body = body
        self.zones = zones
        self.zones_status = zones_status
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, text=UPSTREAM_MARKER)
        if self.body is not None:
            return httpx.Response(200, json=self.body)
        days = int(request.url.params["days"])
        if request.url.path == "/api/zones/daily":
            if self.zones_status != 200:
                return httpx.Response(self.zones_status, text=UPSTREAM_MARKER)
            if self.zones is None:
                return httpx.Response(404)
            return httpx.Response(200, json={"data_type": "time-in-heart-rate-zone",
                                             "unit": "min", "days": self.zones})
        if request.url.path == "/api/summary":
            return httpx.Response(200, json=_summary(days))
        if request.url.path == "/api/points":
            return httpx.Response(200, json={"data_type": "sleep", "items": _sleep_items()})
        return httpx.Response(404)


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for name in ("DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", "DISCORD_REDIRECT_URI",
                 "SESSION_SECRET", "GHC_BASE_URL", "GHC_AUTH_TOKEN", "HEALTH_OWNER_DISCORD_ID"):
        monkeypatch.delenv(name, raising=False)
    ghc.clear_cache()
    yield
    ghc.clear_cache()


@pytest.fixture
def login_on(monkeypatch):
    monkeypatch.setenv("DISCORD_CLIENT_ID", "111222333")
    monkeypatch.setenv("DISCORD_CLIENT_SECRET", "client-secret-for-tests")
    monkeypatch.setenv("DISCORD_REDIRECT_URI", "https://freedomflight.jp/auth/discord/callback")
    monkeypatch.setenv("SESSION_SECRET", SECRET)


@pytest.fixture
def dash_on(monkeypatch, login_on):
    monkeypatch.setenv("GHC_BASE_URL", "http://ghc.test:8000")
    monkeypatch.setenv("GHC_AUTH_TOKEN", GHC_TOKEN)
    monkeypatch.setenv("HEALTH_OWNER_DISCORD_ID", OWNER_ID)


@pytest.fixture
def upstream(monkeypatch):
    fake = FakeGhc()
    monkeypatch.setattr(ghc, "TRANSPORT", httpx.MockTransport(fake))
    return fake


@pytest.fixture
def upstream_zones(monkeypatch):
    fake = FakeGhc(zones=_zone_days())
    monkeypatch.setattr(ghc, "TRANSPORT", httpx.MockTransport(fake))
    return fake


def _client(discord_id: str | None = None) -> TestClient:
    client = TestClient(app, base_url=BASE)
    if discord_id is not None:
        client.cookies.set(auth.SESSION_COOKIE, auth.make_session(auth.config(), discord_id))
    return client


# --- 誰に見えるか -------------------------------------------------------------

def test_anonymous_sees_the_page_as_before(dash_on, upstream):
    client = _client()
    page = client.get("/health")
    assert page.status_code == 200
    assert DASH_MARK not in page.text
    assert "no-store" not in page.headers.get("cache-control", "")
    assert client.get("/panel/health-dashboard").status_code == 404
    assert upstream.requests == []


def test_other_logged_in_user_gets_404(dash_on, upstream):
    client = _client(OTHER_ID)
    assert DASH_MARK not in client.get("/health").text
    assert client.get("/panel/health-dashboard").status_code == 404
    assert upstream.requests == []


def test_owner_gets_the_dashboard_frame(dash_on, upstream):
    page = _client(OWNER_ID).get("/health?days=90")
    assert DASH_MARK in page.text
    assert 'hx-get="/panel/health-dashboard?days=90"' in page.text
    assert page.headers["cache-control"] == "private, no-store"
    assert "Cookie" in page.headers["vary"]


@pytest.mark.parametrize("missing", ["GHC_BASE_URL", "GHC_AUTH_TOKEN", "HEALTH_OWNER_DISCORD_ID"])
def test_disabled_when_a_setting_is_missing(dash_on, upstream, monkeypatch, missing):
    client = _client(OWNER_ID)
    monkeypatch.delenv(missing)
    assert DASH_MARK not in client.get("/health").text
    assert client.get("/panel/health-dashboard").status_code == 404


def test_disabled_when_token_is_too_short(dash_on, upstream, monkeypatch):
    client = _client(OWNER_ID)
    monkeypatch.setenv("GHC_AUTH_TOKEN", "short-token")
    assert client.get("/panel/health-dashboard").status_code == 404


def test_disabled_when_discord_login_is_off(monkeypatch, upstream):
    monkeypatch.setenv("GHC_BASE_URL", "http://ghc.test:8000")
    monkeypatch.setenv("GHC_AUTH_TOKEN", GHC_TOKEN)
    monkeypatch.setenv("HEALTH_OWNER_DISCORD_ID", OWNER_ID)
    client = TestClient(app, base_url=BASE)
    assert DASH_MARK not in client.get("/health").text
    assert client.get("/panel/health-dashboard").status_code == 404


# --- 中身 ---------------------------------------------------------------------

def _panel(days: int | str = 30, lang: str = "ja") -> httpx.Response:
    res = _client(OWNER_ID).get(f"/panel/health-dashboard?days={days}&lang={lang}")
    assert res.status_code == 200
    return res


def test_panel_is_private_and_sends_the_token_only_upstream(dash_on, upstream):
    res = _panel()
    assert res.headers["cache-control"] == "private, no-store"
    assert res.headers["x-robots-tag"] == "noindex, nofollow"
    assert GHC_TOKEN not in res.text
    assert {r.url.path for r in upstream.requests} == {
        "/api/summary", "/api/points", "/api/zones/daily"}
    assert all(r.headers["authorization"] == f"Bearer {GHC_TOKEN}" for r in upstream.requests)


def test_todays_running_total_is_marked_and_left_out_of_the_average(dash_on, upstream):
    html = _panel().text
    assert "歩数" in html
    assert ">1,234<" in html                       # 今日の途中の値
    assert "今日 (途中)" in html
    # 平均・最小・最大は完了した日だけ (8,000 歩) で計算する。
    assert html.count("<dd>8,000</dd>") == 3
    assert "* 今日の値は途中経過" in html


def test_metric_without_records_in_range_shows_last_record_date(dash_on, upstream):
    html = _panel().text
    assert "VO2 Max" in html
    assert "この期間の記録なし (最後の記録 2026/7/6)" in html


def test_measured_metric_shows_latest_day_not_today(dash_on, upstream):
    html = _panel().text
    assert "安静時心拍数" in html
    assert "昨日" in html


def test_untracked_types_are_not_rendered(dash_on, upstream):
    # 対象外の型 (heart-rate) と、GHC が返さなかった指標 (SpO2 など) はタイルを出さない。
    html = _panel().text
    assert "血中酸素" not in html
    assert "体重" in html


def test_sleep_stages_and_schedule(dash_on, upstream):
    html = _panel().text
    assert "睡眠ステージの内訳" in html
    for label in ("深い", "浅い", "レム", "覚醒", "段階の記録なし"):
        assert label in html
    assert "就寝 01:30 → 起床 08:00" in html
    assert "深い 1時間10分" in html


def test_range_is_passed_upstream_and_invalid_falls_back(dash_on, upstream):
    _panel(90)
    assert {r.url.params["days"] for r in upstream.requests} == {"90", "91"}
    upstream.requests.clear()
    html = _panel("9999").text
    assert {r.url.params["days"] for r in upstream.requests} == {"30", "31"}
    assert 'href="/health?days=30#dashboard" aria-current="true"' in html


def test_same_range_is_served_from_memory_for_a_while(dash_on, upstream):
    _panel()
    n = len(upstream.requests)
    _panel()
    assert len(upstream.requests) == n


def test_english_labels(dash_on, upstream):
    html = _panel(lang="en").text
    assert "Steps" in html
    assert "Today (so far)" in html
    assert "歩数" not in html


@pytest.mark.parametrize(
    ("status", "body", "kind"),
    [(500, None, "HTTP 500"), (200, {"unexpected": True}, "invalid response")],
    ids=["upstream-error", "unexpected-shape"],
)
def test_upstream_failure_shows_a_generic_message(dash_on, monkeypatch, status, body, kind):
    monkeypatch.setattr(ghc, "TRANSPORT", httpx.MockTransport(FakeGhc(status, body)))
    html = _panel().text
    assert "記録を取得できませんでした" in html
    assert kind in html
    assert UPSTREAM_MARKER not in html
    assert "ghc.test" not in html


# --- 表示モデルと図 -------------------------------------------------------------

def test_normalize_days():
    assert health_dash.normalize_days("7") == 7
    assert health_dash.normalize_days("90") == 90
    assert health_dash.normalize_days("8") == health_dash.DEFAULT_DAYS
    assert health_dash.normalize_days("abc") == health_dash.DEFAULT_DAYS
    assert health_dash.normalize_days(None) == health_dash.DEFAULT_DAYS


def test_bars_start_at_zero_and_skip_missing_days():
    chart = charts.build_day_bars([10.0, None, 0.0, 5.0], partial_last=True)
    assert chart.n == 3
    assert len(chart.bars) == 2                    # None と 0 は棒を描かない
    assert chart.bars[-1]["partial"] is True
    assert all(f"V {chart.h:.1f} Z" in b["d"] for b in chart.bars)   # 基線まで届く


def test_line_breaks_on_long_gaps_and_keeps_lonely_points():
    chart = charts.build_day_line([60.0, None, None, None, None, 62.0, 61.0], connect_gap=3)
    assert len(chart.dots) == 1                    # 先頭の 1 点は線にならない
    assert chart.path.count("M ") == 1
    assert chart.end is not None


def test_stage_stack_rounds_axis_up_to_the_grid():
    chart = charts.build_stage_stack([[70.0, 200.0, 90.0, 0.0, 30.0], None], 120.0)
    assert chart.vmax == 480.0                     # 合計 390 分 → 8 時間の目盛りまで
    assert [g["v"] for g in chart.grid] == [120.0, 240.0, 360.0, 480.0]
    assert [s["k"] for s in chart.segs] == [0, 1, 2, 4]


def test_span_chart_clips_to_the_axis():
    chart = charts.build_span_chart([(-2.0, 5.0), None, (20.0, 30.0)], 0.0, 24.0)
    assert len(chart.spans) == 2
    assert chart.spans[0]["y"] == 0.0
    assert chart.spans[1]["y"] + chart.spans[1]["h"] <= chart.h
    assert [g["v"] for g in chart.grid] == [0.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0]


def test_schedule_axis_follows_the_records():
    # 前日 18:00 を 0 とした時間数。01:30〜08:00 に寝た日だけなら 0:00〜9:00 の範囲になる。
    assert health_dash._schedule_axis([(7.5, 14.0), None]) == (6.0, 15.0, 3.0)
    # 短い記録だけでも、最低 9 時間ぶんの軸を取る。
    lo, hi, _ = health_dash._schedule_axis([(8.0, 9.0)])
    assert hi - lo == 9.0
    assert health_dash._schedule_axis([None]) == (0.0, 9.0, 3.0)
    # 夜の睡眠と昼の睡眠が混ざって範囲が広がったら、6 時間刻みにして目盛りを減らす。
    assert health_dash._schedule_axis([(7.5, 14.0), (17.0, 25.5)]) == (6.0, 30.0, 6.0)


def test_sleep_tile_uses_the_same_sessions_as_the_stage_chart(dash_on, upstream):
    # GHC の日次集計 (summary) に睡眠の行が無くても、タイルはセッションから値を出す。
    # 11/3 のセッション: 深い 70 + 浅い 200 + レム 90 = 6 時間 00 分 (覚醒 30 分は含めない)。
    html = _panel().text
    assert "睡眠時間 (仮眠を含む)" in html
    assert ">6時間00分<" in html


def test_caddy_keeps_the_machine_token_internal():
    # GHC の機械用トークンは全データを読める。外向きの /health/v2/ では Caddy が ?token= を
    # 403 で返し、Authorization を取り除く。この設定が消えたら気づけるようにする番人。
    path = Path(__file__).resolve().parents[1] / "caddy" / "Caddyfile"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    block = text.split("handle_path /health/v2/* {", 1)[1].split("\n\t}\n", 1)[0]
    for directive in ("respond @ghc_token 403", "uri query -token", "header_up -Authorization"):
        assert directive in block
    # 既定の並びでは uri が respond より先に走るので、route の中でこの順に書いてあること。
    assert (block.index("route {") < block.index("respond @ghc_token 403")
            < block.index("uri query -token") < block.index("reverse_proxy "))


# --- 心拍ゾーン -----------------------------------------------------------------

ZONES_TITLE = "心拍ゾーン別の滞在時間"


def test_zone_chart_stacks_moderate_and_above(dash_on, upstream_zones):
    html = _panel(7).text
    assert ZONES_TITLE in html
    assert "中程度以上。軽いゾーンは表に" in html
    for cls in ("hd-zn-moderate", "hd-zn-vigorous", "hd-zn-peak"):
        assert f'class="hd-seg {cls}"' in html
    # 吹き出し: ある日は内訳、軽いゾーンだけの日はその旨、記録の無い日は「記録なし」。
    assert 'data-d="11/1 (日)" data-v="中程度 30分\nピーク 2分"' in html
    assert 'data-d="11/2 (月)" data-v="中程度以上の記録なし"' in html
    assert 'data-d="10/31 (土)" data-v="記録なし"' in html
    # 「軽い」は図に積まず、表にだけ載せる (安静時を含むと分かる列名で)。
    assert "hd-zn-light" not in html
    assert "軽い (安静時を含む)" in html
    assert "18時間20分" in html                     # 11/1 の軽いゾーン 1,100 分
    # GHC が返す知らないキーは読み飛ばす。
    assert "UNKNOWN" not in html and "SOMETHING_NEW" not in html


def test_zone_request_carries_the_token_and_the_range(dash_on, upstream_zones):
    _panel(90)
    (req,) = [r for r in upstream_zones.requests if r.url.path == "/api/zones/daily"]
    assert req.headers["authorization"] == f"Bearer {GHC_TOKEN}"
    assert req.url.params["days"] == "90"


def test_todays_zone_minutes_are_marked_without_changing_the_colour(dash_on, upstream_zones):
    html = _panel(7).text
    # 今日ぶんは途中。濃淡は負荷の強さに使っているので、色ではなく文字で示す。
    assert 'data-d="11/3 (火)" data-v="中程度 12分\n激しい 5分\n今日は途中経過"' in html
    block = html.split(ZONES_TITLE, 1)[1].split("</h4>", 1)[0]
    assert "今日 (途中)" in block
    assert "hd-seg--partial" not in html
    assert ">12分*<" in html                        # 表では * を付ける


def test_zone_axis_is_scaled_by_what_is_stacked_not_by_the_light_zone():
    dates = [TODAY - timedelta(days=1), TODAY]
    by_date = health_dash._zones_by_date([
        {"local_date": dates[0].isoformat(),
         "zones": {"LIGHT": 1100.0, "MODERATE": 30.0, "VIGOROUS": 0.0, "PEAK": 2.0}},
    ])
    info = health_dash._zone_chart(by_date, dates, TODAY, "ja")
    assert info["chart"].vmax == 40.0               # 32 分 → 10 分刻みの 40 分 (1,100 分ではない)
    assert [g["label"] for g in info["grid"]] == ["10分", "20分", "30分", "40分"]
    assert [l["k"] for l in info["legend"]] == ["moderate", "peak"]
    assert info["partial_today"] is False


@pytest.mark.parametrize(
    ("vmax", "step"),
    [(3, 5), (22, 5), (35, 10), (70, 15), (100, 30), (200, 60), (470, 120), (2000, 240)],
)
def test_zone_grid_step_keeps_the_gridlines_few(vmax, step):
    assert health_dash._zone_step(vmax) == step


def test_zone_axis_uses_hours_for_long_days():
    assert health_dash._fmt_axis_minutes(120, 60, "ja") == "2時間"
    assert health_dash._fmt_axis_minutes(30, 15, "en") == "30m"


def test_ghc_without_the_zone_endpoint_shows_no_zone_block(dash_on, upstream):
    # 口を持たない版の GHC (404)。図も注記も出さず、ほかは今までどおり。
    html = _panel().text
    assert ZONES_TITLE not in html
    assert "取得できませんでした" not in html
    assert "歩数" in html and "安静時心拍数" in html
    assert "軽い (安静時を含む)" not in html


def test_zone_failure_keeps_the_rest_and_is_not_cached(dash_on, monkeypatch):
    fake = FakeGhc(zones_status=500)
    monkeypatch.setattr(ghc, "TRANSPORT", httpx.MockTransport(fake))
    html = _panel().text
    assert "心拍ゾーン別の内訳を取得できませんでした" in html
    assert "記録を取得できませんでした" not in html     # 全体は失敗扱いにしない
    assert "歩数" in html and "睡眠ステージの内訳" in html
    assert UPSTREAM_MARKER not in html
    # 取り損ねた結果は持たない。次に開いたときに取り直す。
    n = len(fake.requests)
    _panel()
    assert len(fake.requests) == 2 * n


def test_zone_shape_error_is_a_zone_failure_only(dash_on, monkeypatch):
    fake = FakeGhc(zones={"not": "a list"})
    monkeypatch.setattr(ghc, "TRANSPORT", httpx.MockTransport(fake))
    html = _panel().text
    assert "心拍ゾーン別の内訳を取得できませんでした" in html
    assert "歩数" in html


def test_zone_block_says_so_when_nothing_is_moderate_or_above(dash_on, monkeypatch):
    zones = [{"local_date": TODAY.isoformat(), "zones": {"LIGHT": 600.0}}]
    monkeypatch.setattr(ghc, "TRANSPORT", httpx.MockTransport(FakeGhc(zones=zones)))
    html = _panel(7).text
    assert ZONES_TITLE in html
    assert "この期間に、中程度以上の記録はありません。" in html
    assert 'class="hd-seg hd-zn-' not in html


def test_zone_labels_in_english(dash_on, upstream_zones):
    html = _panel(7, lang="en").text
    assert "Time in heart rate zones" in html
    assert "Moderate 30m" in html
    assert "Light (incl. rest)" in html
    assert "中程度" not in html
