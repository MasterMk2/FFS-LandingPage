"""`?lang=` を cookie に保存する middleware (純 ASGI 化した _PrefCookieMiddleware)。"""
import pytest
from fastapi.testclient import TestClient

from app.main import app


def test_valid_lang_query_sets_cookie():
    r = TestClient(app).get("/privacy?lang=en")

    assert r.status_code == 200
    cookie = r.headers.get("set-cookie", "")
    assert cookie.startswith("ffs_lang=en;")
    assert "Path=/" in cookie
    assert "SameSite=lax" in cookie


def test_no_cookie_when_same_lang_is_already_saved():
    r = TestClient(app, cookies={"ffs_lang": "en"}).get("/privacy?lang=en")

    assert r.status_code == 200
    assert "set-cookie" not in r.headers


def test_no_cookie_without_lang_or_with_unknown_lang():
    c = TestClient(app)

    assert "set-cookie" not in c.get("/privacy").headers
    assert "set-cookie" not in c.get("/privacy?lang=xx").headers


def test_cookie_is_added_to_htmx_panels_too():
    r = TestClient(app).get("/panel/sysmon?lang=ja")

    assert r.status_code == 200
    assert r.headers.get("set-cookie", "").startswith("ffs_lang=ja;")


@pytest.mark.parametrize("header, lang", [
    ("ja,en;q=0.8", "ja"),
    ("ja-JP", "ja"),
    ("en-US,en;q=0.9,ja;q=0.8", "en"),
    ("de-DE,de;q=0.9,en;q=0.8", "en"),
    ("ko-KR,ko;q=0.9,ja;q=0.8", "ja"),  # 日本語も入れている人には日本語
    ("de-DE,de;q=0.9", "en"),           # ja も en も無い人には英語
    ("ko-KR", "en"),
    ("", "ja"),                         # 設定を送ってこない相手 (検索の巡回など)
    ("*", "ja"),
])
def test_browser_language_decides_when_nothing_is_saved(header, lang):
    r = TestClient(app).get("/privacy", headers={"Accept-Language": header})

    assert f'<html lang="{lang}"' in r.text
    assert "set-cookie" not in r.headers


def test_no_language_header_is_japanese():
    c = TestClient(app)
    c.headers.pop("accept-language", None)

    r = c.get("/privacy")

    assert "accept-language" not in r.request.headers
    assert '<html lang="ja"' in r.text


def test_saved_choice_wins_over_the_browser_language():
    r = TestClient(app, cookies={"ffs_lang": "ja"}).get(
        "/privacy", headers={"Accept-Language": "de-DE"}
    )

    assert '<html lang="ja"' in r.text
