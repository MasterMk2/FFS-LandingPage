"""お知らせ (/news) の記事。

記事はこのファイルの ITEMS に 1 件ずつ足す。並びは日付の新しい順で表示するので、
ファイル内の位置は問わないが、同じ日付どうしはファイルの上にあるものが先に出る
(新しい記事は ITEMS の先頭に足す)。

1 件の形:
    {
        "id": "2026-12-11-home-refresh",   # /news#<id> のアンカー。公開後は変えない
        "date": "2026-12-11",              # 利用者に見えるようになった日 (JST)
        "category": "site",                # CATEGORIES のキー
        "title": {"ja": "...", "en": "..."},
        "body": {"ja": ["段落", ...], "en": ["paragraph", ...]},
        "links": [{"href": "/guide", "ja": "...", "en": "..."}],   # 任意
    }

本文はそのまま文字として出す (HTML は書けない)。リンクは links に書く。
書き間違いがあってもサイトは落とさず、その記事を飛ばすだけにする。形の検査は
tests/test_news.py が行うので、記事を足したら必ずテストを流す。
公開リポジトリなので、LAN のアドレス・ホスト名・メンバーの個人名は書かない。
"""
from __future__ import annotations

import logging
from datetime import date

log = logging.getLogger(__name__)

# 区分の表示名。色は付けず文字だけで示す (style.css の方針: 色は状態と陣営だけ)
CATEGORIES: dict[str, dict[str, str]] = {
    "site": {"ja": "サイト", "en": "Site"},
    "server": {"ja": "サーバー", "en": "Servers"},
    "fix": {"ja": "不具合", "en": "Fix"},
    "community": {"ja": "コミュニティ", "en": "Community"},
}

ITEMS: list[dict] = [
    {
        "id": "2026-12-11-mission-upload-fixed",
        "date": "2026-12-11",
        "category": "fix",
        "title": {
            "ja": "Discord からミッションをアップロードできなかった不具合を直しました",
            "en": "Fixed: missions could not be uploaded from Discord",
        },
        "body": {
            "ja": [
                "12 月 9 日の未明から 11 日の夕方まで、Discord に .miz を投稿してもミッションが登録されない状態でした。"
                "Bot は投稿に反応せず、投稿はチャンネルに残ったままになっていました。",
                "原因はサーバー側の設定ファイルの書き方で、11 日の夕方に直しました。"
                "この間に投稿して登録されなかったミッションは、お手数ですがもう一度投稿してください。",
            ],
            "en": [
                "From early on December 9 until the evening of December 11 (JST), posting a .miz to Discord did not register the mission. "
                "The Bot did not react, and the post stayed in the channel.",
                "The cause was the way a setting was written in a server-side configuration file, and it was fixed on the evening of the 11th. "
                "If you posted a mission during that time and it was not registered, please post it again.",
            ],
        },
        "links": [
            {
                "href": "/known-issues#miz-upload-event-filter",
                "ja": "原因と直し方の記録 (Known Issues)",
                "en": "What went wrong and how it was fixed (Known Issues)",
            },
        ],
    },
    {
        "id": "2026-12-11-dcs-2-9-33",
        "date": "2026-12-11",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.33.31054.1 に更新しました",
            "en": "DCS updated to 2.9.33.31054.1",
        },
        "body": {
            "ja": [
                "全サーバーの DCS を 2.9.33.31054.1 に更新しました。"
                "版が違うとサーバーに入れないので、お使いの DCS も最新にしてください。",
            ],
            "en": [
                "All servers now run DCS 2.9.33.31054.1. "
                "You can't join with a different version, so please update your DCS as well.",
            ],
        },
    },
    {
        "id": "2026-12-11-home-refresh",
        "date": "2026-12-11",
        "category": "site",
        "title": {
            "ja": "トップページを新しくしました",
            "en": "A new look for the home page",
        },
        "body": {
            "ja": [
                "トップに、FFS の F-15 を Blender で作った映像を流すようにしました。"
                "映像に音はなく、右下のボタンで止められます。動きを減らす設定にしている端末では静止画だけを出します。",
                "あわせて、サイトの既定の色を暗い「墨」に変えました。明るい「若葉」がよければ、右上の切り替えで選べます。",
            ],
            "en": [
                "The top of the home page now plays a video of the FFS F-15, made in Blender. "
                "It has no sound, and you can pause it with the button at the bottom right. "
                "Devices set to reduce motion get a still image instead.",
                "The site's default colors are now the dark theme. "
                "If you prefer the light Wakaba theme, pick it with the switch at the top right.",
            ],
        },
        "links": [
            {"href": "/", "ja": "トップページ", "en": "Home page"},
        ],
    },
    {
        "id": "2026-12-11-guide-update",
        "date": "2026-12-11",
        "category": "site",
        "title": {
            "ja": "プレイヤーガイドを今の FFS に合わせて直しました",
            "en": "The player guide now matches today's FFS",
        },
        "body": {
            "ja": [
                "9 月の版のあとに変わったことに合わせて直し、載っていなかった機能を書き足しました。"
                "Discord のチャンネル名とアカウント連携の手順を今のものにしたほか、"
                "ゲーム内チャットのコマンド、リワード、ミッションを作る人への案内、定期再起動と DCS の更新の章を足しています。",
            ],
            "en": [
                "We brought the guide up to date with everything that changed since the September edition and added features it did not cover. "
                "Discord channel names and the account-linking steps are now current, "
                "and there are new chapters on in-game chat commands, Rewards, notes for mission makers, and scheduled restarts and DCS updates.",
            ],
        },
        "links": [
            {"href": "/guide", "ja": "プレイヤーガイド", "en": "Player guide"},
        ],
    },
    {
        "id": "2026-11-28-casttac",
        "date": "2026-11-28",
        "category": "site",
        "title": {
            "ja": "CastTAC を公開しました",
            "en": "CastTAC is now open",
        },
        "body": {
            "ja": [
                "サーバーで自動録画した Tacview (.acmi) を、ブラウザの地図で再生できるサイトです (2D / 3D)。"
                "検索や 1 フライト分の切り出しダウンロード、パイロットごとの戦績のほか、飛行中の機体をライブで見ることもできます。",
            ],
            "en": [
                "CastTAC plays the Tacview (.acmi) files auto-recorded on our servers on a map in your browser (2D / 3D). "
                "You can search, download a single flight, see per-pilot records, or watch aircraft live while they fly.",
            ],
        },
        "links": [
            {"href": "https://casttac.freedomflight.jp/", "ja": "CastTAC", "en": "CastTAC"},
        ],
    },
    {
        "id": "2026-11-01-rewards-ranks-season",
        "date": "2026-11-01",
        "category": "community",
        "title": {
            "ja": "リワードに 15 の階級と四半期ごとのシーズンを加えました",
            "en": "Rewards now has 15 ranks and quarterly seasons",
        },
        "body": {
            "ja": [
                "10 月 30 日に公開したリワードの称号を 15 階級に細かくし、四半期ごとのシーズンを始めました。"
                "最初のシーズンは 2026 年の第 4 四半期 (10〜12 月) です。シーズンの結果は、1 人に 1 つのメダルとして残ります。",
            ],
            "en": [
                "Rewards, which opened on October 30, now splits its titles into 15 ranks, and quarterly seasons have begun. "
                "The first season is Q4 2026 (October to December). Each season leaves one medal per pilot.",
            ],
        },
        "links": [
            {"href": "/rewards", "ja": "リワード", "en": "Rewards"},
        ],
    },
]


def _text(value, lang: str):
    """{"ja": ..., "en": ...} から lang の値を取る。無ければ ja に落とす。"""
    if not isinstance(value, dict):
        return None
    return value.get(lang) or value.get("ja")


def _localize(item: dict, lang: str) -> dict | None:
    """表示用に 1 言語へ畳む。形が崩れていれば None (その記事は出さない)。"""
    try:
        day = date.fromisoformat(item["date"])
        title = _text(item["title"], lang)
        if not item["id"] or not title:
            raise ValueError("id または title が空")
        body = _text(item.get("body"), lang) or []
        if isinstance(body, str):
            body = [body]
        links = []
        for link in item.get("links") or []:
            label = _text(link, lang)
            if link.get("href") and label:
                links.append({
                    "href": link["href"],
                    "label": label,
                    "external": link["href"].startswith(("http://", "https://")),
                })
        category = item.get("category", "")
        return {
            "id": item["id"],
            "date": day,
            "category": category,
            "category_label": _text(CATEGORIES.get(category), lang) or "",
            "title": title,
            "body": [p for p in body if isinstance(p, str) and p],
            "links": links,
        }
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        log.warning("news: 記事 %r を飛ばしました (%s)", item.get("id") if isinstance(item, dict) else item, e)
        return None


def entries(lang: str, limit: int | None = None) -> list[dict]:
    """日付の新しい順。同じ日付どうしは ITEMS の並びのまま (sort は安定)。"""
    rows = [r for r in (_localize(i, lang) for i in ITEMS) if r]
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows[:limit] if limit is not None else rows
