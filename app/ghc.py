"""GoogleHealthCollector (姉妹 repo、以下 GHC) の認証付き API から、本人用ダッシュボードの材料を読む。

- GHC が認証なしで出しているのは心拍だけ (/api/public/*)。ここで読む日次集計と睡眠
  セッションは認証付きの口で、描画した結果は本人のセッションにしか返さない
  (出し分けは main.py)。
- 必要な env (GHC_BASE_URL / GHC_AUTH_TOKEN / HEALTH_OWNER_DISCORD_ID) が揃わないときは
  config() が None になり、機能ごと無効になる (/health の見た目は今までどおり)。
- env は要求ごとに読む (テストで monkeypatch.setenv できるように)。auth.py と同じ流儀。
- トークンと応答本文はログに出さない。
"""
from __future__ import annotations

import asyncio
import hmac
import logging
import os
import re
import time
from dataclasses import dataclass

import httpx

log = logging.getLogger(__name__)

MIN_TOKEN_LENGTH = 32
_DISCORD_ID_RE = re.compile(r"[0-9]{5,25}")
_TIMEOUT = httpx.Timeout(8.0)

# 同じ期間を続けて開いたとき (期間の切り替え、再読み込み) に GHC を叩き直さない秒数。
# 日次の値は 1 日 1 回、当日の歩数などでも GHC 側の同期間隔 (分単位) でしか動かない。
CACHE_TTL = 120.0

# 睡眠セッションは 1 日に複数ある (本睡眠 + 仮眠)。90 日でも 200 件に届かない。
_SLEEP_LIMIT = 1000

# GHC への通信先。None なら httpx 既定 (実ネットワーク)。
# テストでは httpx.MockTransport を差し込んで GHC を偽装する。
TRANSPORT: httpx.AsyncBaseTransport | None = None

_cache: dict[int, tuple[float, dict]] = {}
_lock = asyncio.Lock()


@dataclass(frozen=True)
class Config:
    base_url: str
    token: str
    owner_id: str


def config() -> Config | None:
    """ダッシュボードの設定。揃っていなければ None (= 機能無効)。"""
    base_url = os.getenv("GHC_BASE_URL", "").strip().rstrip("/")
    token = os.getenv("GHC_AUTH_TOKEN", "").strip()
    owner_id = os.getenv("HEALTH_OWNER_DISCORD_ID", "").strip()
    if not (base_url and token and owner_id):
        return None
    if not base_url.startswith(("http://", "https://")):
        log.warning("GHC_BASE_URL の形式が不正なためダッシュボードを無効化")
        return None
    if len(token) < MIN_TOKEN_LENGTH:
        log.warning("GHC_AUTH_TOKEN が %d 文字未満のためダッシュボードを無効化", MIN_TOKEN_LENGTH)
        return None
    if not _DISCORD_ID_RE.fullmatch(owner_id):
        log.warning("HEALTH_OWNER_DISCORD_ID の形式が不正なためダッシュボードを無効化")
        return None
    return Config(base_url, token, owner_id)


def is_owner(cfg: Config | None, discord_id: str | None) -> bool:
    """ログイン中の Discord ユーザーが、データの持ち主本人か。"""
    if cfg is None or not discord_id:
        return False
    return hmac.compare_digest(discord_id, cfg.owner_id)


def clear_cache() -> None:
    _cache.clear()


async def _get_json(client: httpx.AsyncClient, path: str, params: dict) -> dict:
    res = await client.get(path, params=params)
    res.raise_for_status()
    data = res.json()
    if not isinstance(data, dict):
        raise ValueError("unexpected response shape")
    return data


async def fetch(cfg: Config, days: int) -> dict:
    """直近 days 日ぶんの材料を返す: {"summary": ..., "sleep": [...]}。

    失敗は例外で返す (呼び出し側が cache.public_error で分類して画面に出す)。
    """
    async with _lock:
        hit = _cache.get(days)
        if hit is not None and time.monotonic() - hit[0] < CACHE_TTL:
            return hit[1]
        async with httpx.AsyncClient(
            base_url=cfg.base_url,
            timeout=_TIMEOUT,
            transport=TRANSPORT,
            headers={"Authorization": f"Bearer {cfg.token}", "Accept": "application/json"},
        ) as client:
            summary, sleep = await asyncio.gather(
                _get_json(client, "/api/summary", {"days": days}),
                # 睡眠は「起きた日」に付くので、窓の初日ぶんを拾うために 1 日多く取る。
                _get_json(client, "/api/points",
                          {"type": "sleep", "days": days + 1, "limit": _SLEEP_LIMIT}),
            )
        if not isinstance(summary.get("tiles"), list) or not isinstance(summary.get("date"), str):
            raise ValueError("unexpected summary shape")
        items = sleep.get("items")
        if not isinstance(items, list):
            raise ValueError("unexpected sleep shape")
        data = {"summary": summary, "sleep": items}
        _cache[days] = (time.monotonic(), data)
        return data
