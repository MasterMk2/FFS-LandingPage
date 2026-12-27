"""キャンペーンの戦況 (/campaign の先頭、/panel/campaign、Home の 1 行)。

status.json はすべて合成したもの。NOW は 2026-12-28 3:00 (日本時間)。
"""
import asyncio
import json
import re
import time
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app import campaign, main
from app.cache import CachedValue
from app.dcssb import FetchResult

NOW = int(datetime(2026, 12, 28, 3, 0, tzinfo=campaign.JST).timestamp())
MARKER = "internal-detail-9f3a"
JAPANESE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")

ZONES = [
    ("tbilisi", "トビリシ", "Tbilisi-Lochini", "blue", 5),
    ("soganlug", "ソガンルギ", "Soganlug", "blue", 1),
    ("vaziani", "ヴァジアニ", "Vaziani", "blue", 2),
    ("pasanauri", "パサナウリ輸送拠点", "Pasanauri Logistics", "blue", 2),
    ("gudauri", "グダウリ前進FARP", "Gudauri FARP", "blue", 2),
    ("mtskheta", "ムツヘタ前哨", "Mtskheta Outpost", "neutral", 3),
    ("stepantsminda", "ステパンツミンダ前哨", "Stepantsminda Outpost", "neutral", 3),
    ("beslan", "ベスラン", "Beslan", "red", 3),
    ("nalchik", "ナリチク", "Nalchik", "red", 3),
    ("malgobek", "マルゴベク前進FARP", "Malgobek FARP", "red", 2),
    ("prokhladny", "プロフラドヌイ輸送拠点", "Prokhladny Logistics", "red", 2),
    ("minvody", "ミネラルヌイエ・ヴォディ", "Mineralnye Vody", "red", 3),
    ("mozdok", "モズドク", "Mozdok", "red", 5),
]


def _status(now: int = NOW, **over) -> dict:
    """進行中のラウンドの status.json。over で項目を差し替える。"""
    return {
        "schema": 1, "kind": "fdp-public", "updated": now - 20, "map": "Caucasus", "test": True,
        "round": {"no": 24, "state": "active", "started": now - 72000, "deadline": now + 4 * 3600 + 12 * 60 + 30},
        "points": {"red": 18, "blue": 12},
        "zones": [
            {"id": i, "name": {"ja": ja, "en": en}, "kind": "airbase", "owner": owner, "points": points,
             "hq": points == 5, "since": now - 7200}
            for i, ja, en, owner, points in ZONES
        ],
        "links": [["tbilisi", "soganlug"], ["tbilisi", "mtskheta"], ["beslan", "nowhere"]],
        "events": [
            {"t": now - 72000, "type": "round_started", "round": 24},
            {"t": now - 7200, "type": "zone", "round": 24, "zone": "mtskheta", "from": "blue", "to": "neutral", "reason": "lost"},
            {"t": now - 720, "type": "zone", "round": 24, "zone": "beslan", "from": "neutral", "to": "red", "reason": "captured"},
        ],
        "rounds": [
            {"no": 22, "winner": "draw", "how": "timeout", "red": 17, "blue": 17, "started": now - 250000, "ended": now - 160000},
            {"no": 23, "winner": "red", "how": "victory", "red": 29, "blue": 7, "started": now - 160000, "ended": now - 75000},
        ],
        **over,
    }


def _view(lang: str = "ja", **over) -> dict:
    return campaign.view(campaign.parse(_status(**over)), lang, NOW)


def _decided(**over) -> dict:
    return {"no": 24, "state": "decided", "winner": "blue", "how": "victory", "ended": NOW - 180, "next": NOW + 720, **over}


@pytest.fixture
def show(monkeypatch):
    """戦況 (None なら未着) とサーバの一覧を置いて、ページを取る。"""
    def _show(path: str, status: dict | None):
        value = None if status is None else campaign.parse(status)
        monkeypatch.setattr(main.campaign_cache, "_state", CachedValue(value=value))
        servers = [{"name": "FFS open alpha 1", "status": "Running", "address": "host:18101"},
                   {"name": campaign.SERVER_NAME, "status": "Running", "address": "host:18106"}]
        monkeypatch.setattr(main.servers_cache, "_state", CachedValue(value=FetchResult(ok=True, data=servers)))
        response = TestClient(main.app).get(path)
        assert response.status_code == 200
        return response.text
    return _show


# ── ラウンドの状態 ──

def test_active_round_shows_leader_and_time_left():
    ja, en = _view("ja"), _view("en")

    assert (ja["round_no"], ja["decided"], ja["stale"], ja["test"]) == (24, False, False, True)
    assert [(t["label"], t["points"], t["zones"]) for t in ja["teams"]] == [("青", 12, 5), ("赤", 18, 6)]
    assert (ja["side"], ja["result"]) == ("red", "赤が 6 点リード")
    assert (ja["clock"], ja["clock_at"]) == ("締め切りまであと 4 時間 12 分", "7:12")
    assert (en["result"], en["clock"], en["clock_at"]) == ("Red leads by 6", "4 h 12 min until the deadline", "07:12")


def test_equal_points_are_tied_without_a_side():
    view = _view(points={"red": 15, "blue": 15})
    assert (view["side"], view["result"]) == (None, "同点")


@pytest.mark.parametrize("deadline, clock", [
    (NOW + 59, "締め切りまであと 1 分未満"),
    (NOW + 1800, "締め切りまであと 30 分"),
    (NOW, "締め切りを過ぎました。次のラウンドを待っています"),
    (None, None),
])
def test_deadline_near_passed_or_unknown(deadline, clock):
    view = _view(round={"no": 24, "state": "active", "deadline": deadline})
    assert view["clock"] == clock


def test_decided_round_shows_winner_and_next_round():
    view = _view(round=_decided())

    assert (view["decided"], view["side"], view["result"], view["how"]) == (True, "blue", "青の勝ち", "主拠点を両方占領")
    assert (view["clock"], view["clock_at"]) == ("次のラウンドまであと 12 分", "3:12")


@pytest.mark.parametrize("over, side, result, clock", [
    ({"winner": "draw", "how": "timeout", "next": None}, None, "引き分け", "次のラウンドは朝 7:00 の再起動から始まります"),
    ({"winner": "unjudged", "how": "admin", "next": NOW - 5}, None, "判定なし", "次のラウンドを待っています"),
])
def test_decided_without_winner_or_next_round(over, side, result, clock):
    view = _view(round=_decided(**over))
    assert (view["side"], view["result"], view["clock"]) == (side, result, clock)


def test_decided_at_night_points_at_the_morning_restart_only_while_the_server_runs():
    """夜の決着では次の時刻が無い。動いている間だけ、朝の再起動から始まると言う。"""
    night = _decided(next=None)
    edge = NOW - campaign.STALE_SECONDS

    assert _view("ja", round=night)["clock"] == "次のラウンドは朝 7:00 の再起動から始まります"
    assert _view("en", round=night)["clock"] == "The next round starts with the 07:00 JST restart"
    assert _view("ja", round=night)["clock_at"] is None
    assert _view("ja", updated=edge, round=night)["clock"] is not None
    assert _view("ja", updated=edge - 1, round=night)["clock"] is None


def test_stopped_server_does_not_promise_the_next_round_soon():
    """決着のあとサーバーが止まったまま何日たっても、「まもなく始まる」とは言わない。"""
    ended = NOW - 3 * 86400
    ja = _view("ja", updated=ended, round=_decided(ended=ended, next=ended + 900))
    en = _view("en", updated=ended, round=_decided(ended=ended, next=ended + 900))

    assert (ja["stale"], ja["clock"], ja["clock_at"]) == (True, "次のラウンドを待っています", None)
    assert en["clock"] == "Waiting for the next round"


# ── 時刻 ──

@pytest.mark.parametrize("age, stale", [(180, False), (181, True)])
def test_older_than_three_minutes_is_stale(age, stale):
    assert _view(updated=NOW - age)["stale"] is stale


def test_stale_time_has_the_date_when_not_today():
    assert _view("ja", updated=NOW - 6 * 3600)["updated_at"] == "12/27 21:00"
    assert _view("en", updated=NOW - 6 * 3600)["updated_at"] == "Dec 27, 21:00"


def test_future_times_count_as_now():
    status = _status(updated=NOW + 7200)
    for row in status["zones"]:
        row["since"] = NOW + 60
    for row in status["events"]:
        row["t"] = NOW + 60
    view = campaign.view(campaign.parse(status), "ja", NOW)

    assert view["stale"] is False
    assert view["updated_ago"] == "たった今"
    assert {z["since"] for z in view["zones"]} == {e["ago"] for e in view["events"]} == {"たった今"}


@pytest.mark.parametrize("seconds, ja, en", [
    (59, "たった今", "just now"), (720, "12 分前", "12 min ago"),
    (7199, "1 時間前", "1 h ago"), (200000, "2 日前", "2 d ago"),
])
def test_elapsed_time(seconds, ja, en):
    assert _view("ja", updated=NOW - seconds)["updated_ago"] == ja
    assert _view("en", updated=NOW - seconds)["updated_ago"] == en


# ── 拠点・出来事・過去のラウンド ──

@pytest.mark.parametrize("lang", ["ja", "en"])
def test_map_shows_every_known_base_with_its_full_name(lang):
    view = _view(lang)
    names = [z[1] if lang == "ja" else z[2] for z in ZONES]

    assert [m["label"] for m in view["map"]["marks"]] == [z["name"] for z in view["zones"]] == names
    # 図に無い拠点へのつながりは引かない
    assert [(a["id"], b["id"]) for a, b in view["map"]["lines"]] == [("tbilisi", "soganlug"), ("tbilisi", "mtskheta")]


def test_long_name_is_cut_on_the_map_but_not_in_the_list():
    status = _status()
    status["zones"][2]["name"] = {"ja": "あ" * 60, "en": "Forward Operating Base Long Name"}
    ja = campaign.view(campaign.parse(status), "ja", NOW)
    en = campaign.view(campaign.parse(status), "en", NOW)

    assert ja["zones"][2]["name"] == "あ" * campaign.NAME_MAX
    assert ja["map"]["marks"][2]["label"] == "ああああ…"
    assert en["zones"][2]["name"] == "Forward Operating Base Long Name"
    assert en["map"]["marks"][2]["label"] == "Forward Op…"


def test_unknown_base_is_listed_but_not_on_the_map():
    status = _status()
    status["zones"].append({"id": "new_base", "owner": "blue", "points": 1})
    view = campaign.view(campaign.parse(status), "ja", NOW)

    assert view["zones"][-1]["name"] == "new_base"
    assert view["zones"][-1]["since"] is None
    assert "new_base" not in [m["id"] for m in view["map"]["marks"]]


def test_events_are_newest_first_with_text_for_each_kind():
    def zone(reason, was, to):
        return {"t": NOW - 60, "type": "zone", "round": 24, "zone": "beslan", "from": was, "to": to, "reason": reason}

    events = [
        {"t": NOW - 90000, "type": "round_started", "round": 24},
        zone("captured", "neutral", "red"), zone("lost", "red", "neutral"),
        zone("admin", "neutral", "blue"), zone("something-new", "blue", "red"),
        {"t": NOW - 30, "type": "round_decided", "round": 24, "winner": "blue", "how": "victory", "red": 9, "blue": 29},
    ]
    rows = _view(events=events)["events"]

    assert [(r["side"], r["text"]) for r in rows] == [
        ("blue", "第 24 ラウンドが決着: 青の勝ち"),
        ("red", "ベスランが青から赤に"),
        ("blue", "運営の操作でベスランが中立から青に"),
        ("neutral", "赤がベスランの守備を失い、中立に"),
        ("red", "赤がベスランを占領"),
        (None, "第 24 ラウンドが始まりました"),
    ]
    assert (rows[-1]["ago"], rows[-1]["at"], rows[-1]["iso"]) == ("1 日前", "12/27 2:00", "2026-12-27T02:00:00+09:00")


def test_past_rounds_are_newest_first():
    rows = _view()["rounds"]
    assert [(r["no"], r["side"], r["result"], r["how"], r["blue"], r["red"]) for r in rows] == [
        (23, "red", "赤の勝ち", "主拠点を両方占領", 7, 29),
        (22, None, "引き分け", "締め切りの時点の点", 17, 17),
    ]


# ── 検査 ──

def test_malformed_rows_are_dropped_one_by_one():
    good = _status()
    status = _status(
        zones=[None, "x", {"id": "../x", "owner": "blue", "points": 1}, {"id": "a", "owner": "green", "points": 1},
               {"id": "a", "owner": ["blue"], "points": 1}, {"id": "a", "owner": "red", "points": True}, good["zones"][0]],
        links=["x", ["a"], ["a", 1], ["tbilisi", "soganlug"]],
        events=[{"t": "now", "type": "round_started", "round": 1}, {"t": NOW, "type": "capture_started", "round": 1},
                {"t": NOW, "type": "zone", "zone": "beslan", "from": "x", "to": "red"},
                {"t": 10 ** 18, "type": "round_started", "round": 1}, good["events"][0]],
        rounds=[{"no": 1}, {"no": -1, "winner": "red"}, {"no": 2, "winner": "red", "how": "?", "red": "9"}],
    )
    data = campaign.parse(status)

    assert [z["id"] for z in data["zones"]] == ["tbilisi"]
    assert data["links"] == [["tbilisi", "soganlug"]]
    assert [e["type"] for e in data["events"]] == ["round_started"]
    assert data["rounds"] == [{"no": 2, "winner": "red", "how": None, "blue": None, "red": None, "ended": None}]


@pytest.mark.parametrize("status", [
    None, [], {}, _status(schema=2), _status(kind="state"), _status(updated=None), _status(updated=float(NOW)),
    _status(points={"red": 1}), _status(points=None), _status(round=None), _status(round={"no": 1, "state": "paused"}),
    _status(round={"no": 1, "state": "decided"}),
])
def test_broken_frame_is_rejected(status):
    with pytest.raises(ValueError):
        campaign.parse(status)


def test_unknown_keys_never_reach_the_page(show):
    status = _status(int(time.time()), players=[MARKER], build=MARKER)
    status["round"]["funds"] = MARKER
    status["zones"][0].update(garrison=MARKER, position={"lat": MARKER})
    status["events"][-1]["unit"] = MARKER

    assert MARKER not in repr(campaign.parse(status))
    assert MARKER not in show("/campaign?lang=ja", status)


def test_names_are_escaped_and_never_break_the_page(show):
    status = _status(int(time.time()))
    for zone in status["zones"]:    # 略図・一覧・出来事の文のどこに出ても
        zone["name"] = {"ja": "<script>alert(1)</script>"}
    status["zones"][1]["name"] = {"ja": "壊れた\ud800文字"}
    html = show("/campaign?lang=ja", status)

    assert "<script>alert(1)" not in html
    assert "&lt;script&gt;" in html
    assert "壊れた?文字" in html


# ── ファイルの読み取り ──

@pytest.fixture
def status_file(monkeypatch, tmp_path):
    path = tmp_path / "status.json"
    monkeypatch.setattr(campaign, "STATUS_FILE", path)
    monkeypatch.setattr(main.campaign_cache, "_state", CachedValue())
    return path


def _refresh():
    asyncio.run(main.campaign_cache._refresh_once())
    return main.campaign_cache.get().value


def test_reads_the_file_and_keeps_the_last_good_value(status_file):
    assert _refresh() is None    # まだ無い

    text = json.dumps(_status(), ensure_ascii=False)
    status_file.write_text(text, encoding="utf-8")
    good = _refresh()
    assert good["round"]["no"] == 24

    status_file.write_text(text[:len(text) // 2], encoding="utf-8")    # 書きかけ
    assert _refresh() == good
    newer = json.dumps(_status(round={"no": 25, "state": "active"}), ensure_ascii=False)
    status_file.write_text(newer + " " * campaign.MAX_BYTES, encoding="utf-8")    # 大きすぎる
    assert _refresh() == good
    status_file.unlink()
    assert _refresh() == good


# ── ページ ──

@pytest.mark.parametrize("lang, words", [
    ("ja", ["いまの戦況", "第 24 ラウンド", "進行中", "試験中", "赤が 6 点リード", "締め切りまであと 4 時間 12 分", "赤がベスランを占領"]),
    ("en", ["Current situation", "Round 24", "In progress", "Testing", "Red leads by 6", "4 h 12 min until", "Red captured Beslan"]),
])
def test_first_html_has_the_situation_above_the_guide(show, lang, words):
    html = show(f"/campaign?lang={lang}", _status(int(time.time())))
    situation, guide = html.split('id="howto"')

    for word in words:
        assert word in situation
    assert 'hx-get="/panel/campaign"' in situation
    assert 'id="start"' in guide
    assert 'class="notice"' not in situation


def test_english_situation_has_no_japanese(show):
    assert not JAPANESE.search(show("/panel/campaign?lang=en", _status(int(time.time()))))


def test_panel_is_a_fragment(show):
    html = show("/panel/campaign?lang=ja", _status(int(time.time())))

    assert "<html" not in html
    assert "赤が 6 点リード" in html


@pytest.mark.parametrize("lang, text", [("ja", "戦況がまだ届いていません"), ("en", "No campaign data yet")])
def test_not_delivered_yet_still_shows_the_guide(show, lang, text):
    html = show(f"/campaign?lang={lang}", None)

    assert text in html
    assert 'id="start"' in html


def test_stale_situation_keeps_the_last_values(show):
    now = int(time.time())
    html = show("/panel/campaign?lang=ja", _status(now, updated=now - 1500))

    assert "の戦況です。サーバーが止まっているか、再起動中です。" in html
    assert "赤が 6 点リード" in html
    assert "status-up" not in html


@pytest.mark.parametrize("lang, text", [
    ("ja", "次のラウンドは朝 7:00 の再起動から始まります"),
    ("en", "The next round starts with the 07:00 JST restart"),
])
def test_night_decision_is_shown_on_the_page_and_home(show, lang, text):
    now = int(time.time())
    night = {"no": 24, "state": "decided", "winner": "blue", "how": "victory", "ended": now - 180}
    running, stopped = _status(now, round=night), _status(now, round=night, updated=now - 1500)

    assert re.search(rf'<p class="camp-clock">{re.escape(text)}</p>', show(f"/panel/campaign?lang={lang}", running))
    assert re.search(rf'class="sr-campaign".*? · {re.escape(text)}</a>', re.sub(r"\s*\n\s*", "", show(f"/?lang={lang}", running)))
    for path in ("/panel/campaign", "/"):
        assert text not in show(f"{path}?lang={lang}", stopped)


def test_elapsed_time_and_clock_are_read_as_two_words(show):
    now = int(time.time())
    html = show("/panel/campaign?lang=ja", _status(now, events=[{"t": now - 720, "type": "round_started", "round": 24}]))
    text = re.sub(r"<[^>]+>", "", re.search(r"<time .*?</time>", html, re.S).group(0))

    assert re.fullmatch(r"12 分前 (\d+/\d+ )?\d+:\d\d", text)


def test_long_unbroken_names_wrap_instead_of_widening_the_page():
    """切れ目の無い長い名前が、出来事の行からはみ出してスマホの画面全体を広げないこと。"""
    css = (main.BASE_DIR / "static" / "style.css").read_text(encoding="utf-8")
    wrapped = [s for rule in re.findall(r"([^{}]+)\{overflow-wrap:anywhere\}", css) for s in re.sub(r"/\*.*?\*/", "", rule, flags=re.S).split(",")]

    assert {".camp-events li", ".camp-zones td:first-child"} <= {s.strip() for s in wrapped}


def test_no_events_and_no_rounds(show):
    html = show("/panel/campaign?lang=ja", _status(int(time.time()), events=[], rounds=[]))

    assert "まだ出来事はありません。" in html
    assert "終わったラウンドの記録はまだありません。" in html


def test_older_events_and_rounds_are_folded(show):
    now = int(time.time())
    status = _status(now)
    status["events"] = status["events"][:1] * 100
    status["rounds"] = status["rounds"][:1] * 100
    html = show("/panel/campaign?lang=ja", status)

    assert "これより前の出来事 (72 件)" in html
    assert "これより前のラウンド (55 回)" in html


# ── Home ──

@pytest.mark.parametrize("lang, text", [
    ("ja", "戦況: 青 12 – 赤 18 · 締め切りまであと 4 時間 12 分"),
    ("en", "Campaign: Blue 12 – Red 18 · 4 h 12 min until the deadline"),
])
def test_home_adds_one_line_to_the_campaign_server_only(show, lang, text):
    html = show(f"/?lang={lang}", _status(int(time.time())))
    lines = re.findall(r'<a class="sr-campaign" href="/campaign">(.*?)</a>', html, re.S)

    assert [re.sub(r"\s+", " ", line).strip() for line in lines] == [text]
    assert html.index("FFS open alpha 1") < html.index(campaign.SERVER_NAME) < html.index("sr-campaign")


def test_home_line_when_decided_and_stale(show):
    now = int(time.time())
    decided = {"no": 24, "state": "decided", "winner": "blue", "how": "victory"}
    html = show("/?lang=ja", _status(now, round=decided, updated=now - 1500))

    assert re.search(r"の戦況: 青の勝ち · 青 12 – 赤 18</a>", re.sub(r"\s*\n\s*", "", html))


def test_home_has_no_line_before_the_first_delivery(show):
    assert "sr-campaign" not in show("/?lang=ja", None)
