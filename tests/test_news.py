"""お知らせ (/news) と Home の最新 3 件。

記事 (app/news.py の ITEMS) を足したら、このテストで形を確かめる。
サイトは書き間違いの記事を飛ばすだけで落ちないので、ここで落とす。
"""
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient
from markupsafe import escape

from app import main, news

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
