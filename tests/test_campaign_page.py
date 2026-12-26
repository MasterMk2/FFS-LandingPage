import re

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


@pytest.mark.parametrize("lang, words", [
    ("ja", ["まず何をすればいいか", "ステパンツミンダ前哨", "毎朝 7:00 に自動で再起動", "敵の車列"]),
    ("en", ["What to do first", "Stepantsminda Outpost", "restarts automatically at 07:00 JST", "Enemy convoys"]),
])
def test_campaign_page_shows_the_guide_in_both_languages(lang, words):
    response = client.get(f"/campaign?lang={lang}")

    assert response.status_code == 200
    for word in words:
        assert word in response.text


@pytest.mark.parametrize("lang", ["ja", "en"])
def test_table_of_contents_points_at_existing_sections(lang):
    html = client.get(f"/campaign?lang={lang}").text
    toc = re.search(r'<nav class="guide-toc".*?</nav>', html, re.S).group(0)
    targets = re.findall(r'href="#([a-z]+)"', toc)

    assert len(targets) == 9
    assert targets == re.findall(r'<section class="guide-sec" id="([a-z]+)"', html)


def test_english_page_has_no_japanese_except_the_language_name():
    html = client.get("/campaign?lang=en").text
    body = re.search(r'<section class="guide-page">.*</section>', html, re.S).group(0)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S).replace("日本語 / English", "")

    assert not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", body)


@pytest.mark.parametrize("lang", ["ja", "en"])
def test_guide_links_to_the_campaign_page(lang):
    html = client.get(f"/guide?lang={lang}").text
    body = re.search(r'<section class="guide-page">.*</section>', html, re.S).group(0)

    assert 'href="/campaign"' in body
    assert 'href="/campaign#rounds"' in body


@pytest.mark.parametrize("path, current", [("/campaign", "Campaign"), ("/guide", "Guide"), ("/", "Home")])
def test_top_nav_links_to_campaign_and_marks_only_the_current_page(path, current):
    html = client.get(f"{path}?lang=ja").text
    nav = re.search(r'<nav class="top-nav".*?</nav>', html, re.S).group(0)

    assert re.search(r'<a href="/campaign"[^>]*>Campaign</a>', nav)
    assert re.findall(r'aria-current="page">([^<]+)</a>', nav) == [current]
