"""お知らせ (/news) と Home の最新 3 件。

記事 (app/news.py の ITEMS) を足したら、このテストで形を確かめる。
サイトは書き間違いの記事を飛ばすだけで落ちないので、ここで落とす。
"""
import asyncio
import json
import re
from datetime import date
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from markupsafe import escape

from app import dcssb, main, news
from app.cache import CachedValue

LANGS = ("ja", "en")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


@pytest.fixture
def client():
    return TestClient(main.app)


# ── 記事データの形 ──

def test_items_have_required_fields_in_both_languages():
    for item in news.ITEMS:
        assert ID_RE.match(item["id"]), item["id"]
        date.fromisoformat(item["date"])
        assert item["category"] in news.CATEGORIES, item["id"]
        for lang in LANGS:
            assert item["title"][lang].strip(), (item["id"], lang)
            body = item["body"][lang]
            assert isinstance(body, list) and body, (item["id"], lang)
            assert all(isinstance(p, str) and p.strip() for p in body), (item["id"], lang)
            # 本文は autoescape のまま出すので、HTML を書いても効かない (links を使う)
            assert all("<" not in p for p in body), (item["id"], lang)
        for link in item.get("links", []):
            for key in ("href", "href_en"):
                if key in link:
                    assert link[key].startswith(("/", "https://")), (item["id"], link[key])
            for lang in LANGS:
                assert link[lang].strip(), (item["id"], lang)


def test_item_ids_are_unique():
    ids = [i["id"] for i in news.ITEMS]
    assert len(ids) == len(set(ids))


def test_every_item_is_shown():
    # _localize が飛ばした記事 (形の崩れ) が無いこと
    for lang in LANGS:
        assert len(news.entries(lang)) == len(news.ITEMS)


def test_entries_are_newest_first_and_keep_file_order_within_a_day(monkeypatch):
    def item(id_, day):
        return {"id": id_, "date": day, "category": "site",
                "title": {"ja": id_, "en": id_}, "body": {"ja": ["b"], "en": ["b"]}}

    monkeypatch.setattr(news, "ITEMS", [
        item("old", "2026-01-01"), item("new-a", "2026-03-01"),
        item("mid", "2026-02-01"), item("new-b", "2026-03-01"),
    ])
    assert [e["id"] for e in news.entries("ja")] == ["new-a", "new-b", "mid", "old"]
    assert [e["id"] for e in news.entries("ja", limit=2)] == ["new-a", "new-b"]


def test_by_month_groups_newest_month_first(monkeypatch):
    def item(id_, day):
        return {"id": id_, "date": day, "category": "site",
                "title": {"ja": id_, "en": id_}, "body": {"ja": ["b"], "en": ["b"]}}

    monkeypatch.setattr(news, "ITEMS", [
        item("a", "2026-04-19"), item("b", "2026-12-11"), item("c", "2026-12-01"),
    ])
    ja = news.by_month("ja")
    assert [(g["id"], g["label"], [i["id"] for i in g["rows"]]) for g in ja] == [
        ("2026-12", "2026 年 12 月", ["b", "c"]),
        ("2026-04", "2026 年 4 月", ["a"]),
    ]
    assert [g["label"] for g in news.by_month("en")] == ["December 2026", "April 2026"]


def test_broken_item_is_skipped_not_fatal(monkeypatch, client):
    good = {"id": "good", "date": "2026-03-01", "category": "site",
            "title": {"ja": "良い記事", "en": "Good"}, "body": {"ja": ["本文"], "en": ["Body"]}}
    monkeypatch.setattr(news, "ITEMS", [
        {"id": "bad-date", "date": "2026-13-40", "title": {"ja": "x"}},
        {"id": "no-title", "date": "2026-03-02"},
        good,
    ])
    assert [e["id"] for e in news.entries("ja")] == ["good"]
    assert client.get("/news?lang=ja").status_code == 200
    assert client.get("/?lang=ja").status_code == 200


def test_missing_english_falls_back_to_japanese(monkeypatch):
    monkeypatch.setattr(news, "ITEMS", [
        {"id": "ja-only", "date": "2026-03-01", "category": "fix",
         "title": {"ja": "日本語だけ"}, "body": {"ja": ["本文"]}},
    ])
    [e] = news.entries("en")
    assert e["title"] == "日本語だけ"
    assert e["category_label"] == "Fix"


# ── /news ──

@pytest.mark.parametrize("lang", LANGS)
def test_news_page_lists_every_item(client, lang):
    res = client.get(f"/news?lang={lang}")
    assert res.status_code == 200
    html = res.text
    for e in news.entries(lang):
        assert f'id="{e["id"]}"' in html
        assert str(escape(e["title"])) in html
    # ナビの News が今のページを指す
    assert '<a href="/news" aria-current="page">News</a>' in html


def test_news_page_has_month_index(client):
    html = client.get("/news?lang=ja").text
    for g in news.by_month("ja"):
        assert f'<a href="#news-month-{g["id"]}">{g["label"]}</a>' in html
        assert f'id="news-month-{g["id"]}"' in html


def test_news_page_escapes_body(monkeypatch, client):
    monkeypatch.setattr(news, "ITEMS", [
        {"id": "x", "date": "2026-03-01", "category": "site",
         "title": {"ja": "t", "en": "t"}, "body": {"ja": ["<script>alert(1)</script>"], "en": ["e"]}},
    ])
    html = client.get("/news?lang=ja").text
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_news_page_external_links_open_in_new_tab(monkeypatch, client):
    monkeypatch.setattr(news, "ITEMS", [
        {"id": "x", "date": "2026-03-01", "category": "site",
         "title": {"ja": "t", "en": "t"}, "body": {"ja": ["b"], "en": ["b"]},
         "links": [{"href": "https://example.com/", "ja": "外", "en": "out"},
                   {"href": "/guide", "ja": "内", "en": "in"}]},
    ])
    html = client.get("/news?lang=ja").text
    assert '<a href="https://example.com/" target="_blank" rel="noopener">' in html
    assert '<a href="/guide">内</a>' in html


def test_news_page_empty_state(monkeypatch, client):
    monkeypatch.setattr(news, "ITEMS", [])
    html = client.get("/news?lang=ja").text
    assert "まだお知らせはありません。" in html


# ── Home ──

def test_home_shows_latest_three_linking_to_anchors(client):
    html = client.get("/?lang=ja").text
    latest = news.entries("ja")[:3]
    assert 'id="home-news-title"' in html
    for e in latest:
        assert f'href="/news#{e["id"]}"' in html
    for e in news.entries("ja")[3:]:
        assert f'href="/news#{e["id"]}"' not in html
    assert '<a href="/news">すべてのお知らせ</a>' in html
    # 見出しは h2。ページの h1 はムービーの見出しだけ
    assert html.count("<h1") == 1


def test_home_hides_news_section_when_empty(monkeypatch, client):
    monkeypatch.setattr(news, "ITEMS", [])
    html = client.get("/?lang=ja").text
    assert 'id="home-news-title"' not in html


def test_nav_has_news_link_on_every_page(client):
    html = client.get("/privacy?lang=en").text
    assert '<a href="/news">News</a>' in html


# ── Bot で公開したお知らせ (GET /news/published) ──

# Bot 側 (ffs-dcs-server-ops の ffs_dcsupdate/news_published.sample.json) と同じ見本
SAMPLE = json.loads((Path(__file__).parent / "fixtures" / "news_published.sample.json").read_text(encoding="utf-8"))


def _item(id_, day, **kw):
    return {"id": id_, "date": day, "category": "site",
            "title": {"ja": id_, "en": id_}, "body": {"ja": ["b"], "en": ["b"]}, **kw}


def test_sample_items_pass_the_same_checks_as_repo_items():
    for it in news.remote_items(SAMPLE):
        assert ID_RE.match(it["id"])
        date.fromisoformat(it["date"])
        assert it["category"] in news.CATEGORIES
        for lang in LANGS:
            assert it["title"][lang].strip()
            assert it["body"][lang] and all(p.strip() and "<" not in p for p in it["body"][lang])


def test_remote_items_sorted_by_published_at_and_tolerant_of_junk():
    rows = news.remote_items({"items": [
        {**_item("a", "2026-03-01"), "published_at": "2026-03-01T10:00:00+09:00"},
        "junk", None,
        {**_item("b", "2026-03-01"), "published_at": "2026-03-01T12:00:00+09:00"},
    ]})
    assert [r["id"] for r in rows] == ["b", "a"]
    assert news.remote_items(None) == [] and news.remote_items({"items": "x"}) == []


def test_entries_merge_remote_newest_first_and_repo_wins_on_same_id(monkeypatch):
    monkeypatch.setattr(news, "ITEMS", [_item("own", "2026-03-01"), _item("dup", "2026-02-01")])
    remote = news.remote_items({"items": [
        {**_item("r-new", "2026-03-01"), "published_at": "2026-03-01T12:00:00+09:00"},
        {**_item("r-later", "2026-04-01"), "published_at": "2026-04-01T08:00:00+09:00"},
        {**_item("dup", "2026-02-01", title={"ja": "Bot の版", "en": "bot"}), "published_at": "x"},
    ]})
    rows = news.entries("ja", remote=remote)
    assert [r["id"] for r in rows] == ["r-later", "r-new", "own", "dup"]
    assert rows[-1]["title"] == "dup"   # リポジトリの記事が勝つ
    assert [g["id"] for g in news.by_month("ja", remote=remote)] == ["2026-04", "2026-03", "2026-02"]


def test_bad_remote_rows_are_skipped(monkeypatch):
    monkeypatch.setattr(news, "ITEMS", [])
    remote = news.remote_items({"items": [
        _item("Bad ID", "2026-03-01"), _item("no-date", "x"), {"id": "no-title", "date": "2026-03-01"},
        _item("ok", "2026-03-01"),
    ]})
    assert [r["id"] for r in news.entries("ja", remote=remote)] == ["ok"]


def test_unsafe_links_are_dropped(monkeypatch):
    monkeypatch.setattr(news, "ITEMS", [_item("x", "2026-03-01", links=[
        {"href": "javascript:alert(1)", "ja": "a", "en": "a"},
        {"href": "//evil.example/", "ja": "b", "en": "b"},
        {"href": "http://plain.example/", "ja": "c", "en": "c"},
        {"href": "/guide", "ja": "d", "en": "d"},
        {"href": "https://ok.example/", "ja": "e", "en": "e"},
    ])])
    [row] = news.entries("ja")
    assert [l["href"] for l in row["links"]] == ["/guide", "https://ok.example/"]


def _mock_dcssb(monkeypatch, handler):
    monkeypatch.setattr(dcssb, "TRANSPORT", httpx.MockTransport(handler))


def test_fetch_reads_published_news_with_api_key(monkeypatch):
    seen = {}

    def handler(request):
        seen["path"], seen["key"] = request.url.path, request.headers.get("x-api-key")
        return httpx.Response(200, json=SAMPLE)

    monkeypatch.setattr(dcssb, "DCSSB_API_KEY", "k")
    _mock_dcssb(monkeypatch, handler)
    rows = asyncio.run(main._fetch_news_remote())
    assert seen == {"path": "/news/published", "key": "k"}
    assert [r["id"] for r in rows] == [i["id"] for i in SAMPLE["items"]]


def test_fetch_keeps_last_good_value_when_bot_is_down(monkeypatch):
    previous = news.remote_items(SAMPLE)
    monkeypatch.setattr(main.news_cache, "_state", CachedValue(value=previous))
    _mock_dcssb(monkeypatch, lambda request: httpx.Response(404, text="Not Found"))
    assert asyncio.run(main._fetch_news_remote()) == previous
    monkeypatch.setattr(main.news_cache, "_state", CachedValue())
    assert asyncio.run(main._fetch_news_remote()) == []


def test_published_news_shows_on_news_page_and_home(monkeypatch, client):
    monkeypatch.setattr(main.news_cache, "_state", CachedValue(value=news.remote_items(SAMPLE)))
    newest = SAMPLE["items"][0]
    # Home は最新 3 件だけなので、見本より新しい記事が増えても押し出されないようにする
    monkeypatch.setattr(news, "ITEMS", [i for i in news.ITEMS if i["date"] < newest["date"]])
    page = client.get("/news?lang=ja").text
    assert f'id="{newest["id"]}"' in page and str(escape(newest["title"]["ja"])) in page
    assert '<a href="#news-month-2026-12">' in page
    home = client.get("/?lang=en").text
    assert f'href="/news#{newest["id"]}"' in home and str(escape(newest["title"]["en"])) in home


def test_pages_render_without_bot(monkeypatch, client):
    monkeypatch.setattr(main.news_cache, "_state", CachedValue())
    assert client.get("/news?lang=ja").status_code == 200
    assert 'id="home-news-title"' in client.get("/?lang=ja").text
