"""表示テーマ (墨 / 若葉) の解決。

解決順は i18n の言語と同じ:
  1. ``?theme=`` query param (middleware が cookie にも保存する)
  2. ``ffs_theme`` cookie
  3. ``dark`` (既定。Home 最上部のムービーの夜の格納庫に合わせた墨)

CSS は data-theme 属性が無いときも墨になる (若葉は data-theme="wakaba" のときだけ)。
"""
from __future__ import annotations

THEMES = ("dark", "wakaba")
DEFAULT = "dark"
COOKIE_NAME = "ffs_theme"
COOKIE_MAX_AGE = 365 * 24 * 3600


def normalize(raw: str | None) -> str | None:
    if not raw:
        return None
    v = raw.strip().lower()
    return v if v in THEMES else None


def resolve(request) -> str:
    return (
        normalize(request.query_params.get("theme"))
        or normalize(request.cookies.get(COOKIE_NAME))
        or DEFAULT
    )
