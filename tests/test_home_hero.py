"""Home 最上部のムービーと、サイト共通のヘッダー。"""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app import main
from app.cache import CachedValue
from app.dcssb import FetchResult


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def running_servers(monkeypatch):
    servers = [
        {"name": "alpha 1", "status": "Running", "address": "host:18101",
         "mission": {"name": "M1", "theatre": "Caucasus"}, "players": [{"nick": "a"}, {"nick": "b"}]},
        {"name": "alpha 2", "status": "Shutdown", "address": "host:18102"},
    ]
    monkeypatch.setattr(main.servers_cache, "_state", CachedValue(
        value=FetchResult(ok=True, data=servers), fetched_at=datetime.now().astimezone()))


def test_home_has_video_poster_and_one_h1(client):
    html = client.get("/?lang=ja").text

    assert 'id="home-hero-video"' in html
    assert "media/ffs-hero-1080p.webm" in html
    assert "media/ffs-hero-720p.mp4" in html
    assert "media/ffs-hero-poster.jpg" in html
    # 見出しはムービーの h1 だけ。ヘッダーの FFS は div
    assert html.count("<h1") == 1
    assert 'id="home-hero-title"' in html
    assert '<div class="brand">' in html


def test_home_offers_discord_and_drops_the_banner(client):
    html = client.get("/?lang=ja").text

    assert "Discord に参加する" in html
    assert f'href="{main.templates.env.globals["discord_invite"]}"' in html
    # 参加の行動はムービーの中のボタンだけ。上の案内バーは出さない
    assert 'id="dbar"' not in html


def test_other_pages_keep_the_banner_and_h1_brand(client):
    html = client.get("/privacy?lang=ja").text

    assert 'id="dbar"' in html
    assert '<h1 class="brand">' in html
    assert 'id="home-hero-video"' not in html


def test_hero_live_line_counts_servers(client, running_servers):
    html = client.get("/?lang=ja").text

    assert "稼働 1 / 2 ・ 接続中 2 人" in html
    assert 'href="#home-servers-title"' in html


def test_hero_live_line_falls_back_when_not_fetched(client, monkeypatch):
    monkeypatch.setattr(main.servers_cache, "_state", CachedValue())
    html = client.get("/?lang=ja").text

    assert 'class="home-hero-live" href="#home-servers-title">サーバ</a>' in html


def test_hero_in_english(client, running_servers):
    html = client.get("/?lang=en").text

    assert "Join us on Discord" in html
    assert "1 of 2 servers up · 2 online" in html
    assert 'data-label-pause="Pause video"' in html


@pytest.mark.parametrize("name,ctype", [
    ("ffs-hero-1080p.webm", "video/webm"),
    ("ffs-hero-720p.mp4", "video/mp4"),
])
def test_hero_video_supports_range_requests(client, name, ctype):
    # iOS Safari は Range に 206 を返さない動画を再生しない
    r = client.get(f"/static/media/{name}", headers={"Range": "bytes=0-1"})

    assert r.status_code == 206
    assert r.headers["content-type"] == ctype
    assert r.headers["content-range"].startswith("bytes 0-1/")
    assert len(r.content) == 2
