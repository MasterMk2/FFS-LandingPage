"""JA/EN i18n.  UI chrome strings live here; long prose is handled inline in
templates with ``{% if lang == 'ja' %}`` blocks.

Language resolution order:
  1. ``?lang=`` query param (the middleware also persists it to a cookie)
  2. ``ffs_lang`` cookie
  3. ``Accept-Language`` header (first ja/en tag; ``en`` if it only lists other languages)
  4. ``ja`` (default: no header, as with most search crawlers)
"""
from __future__ import annotations

LANGS = ("ja", "en")
COOKIE_NAME = "ffs_lang"
COOKIE_MAX_AGE = 365 * 24 * 3600

MESSAGES: dict[str, dict[str, str]] = {
    # ── base.html ──
    "dbar_text": {
        "ja": "FFS Discord に参加しませんか？",
        "en": "Join the FFS Discord?",
    },
    "dbar_sub": {
        "ja": " — サーバー起動・音声・イベントの連絡はこちらで",
        "en": " — server startup, voice comms and event announcements",
    },
    "dbar_cta": {
        "ja": "参加する →",
        "en": "Join →",
    },
    "dbar_close": {
        "ja": "閉じる",
        "en": "Close",
    },
    "dbar_close_aria": {
        "ja": "このお知らせを閉じる",
        "en": "Dismiss this notice",
    },
    "theme_switch_aria": {"ja": "表示テーマ", "en": "Color theme"},
    "theme_wakaba": {"ja": "若葉", "en": "Wakaba"},
    "theme_dark": {"ja": "墨", "en": "Dark"},
    "nav_aria": {"ja": "サイト内の移動", "en": "Site navigation"},
    "footer_privacy": {
        "ja": "プライバシーポリシー",
        "en": "Privacy Policy",
    },
    # ── home.html ──
    "home_lead": {
        "ja": (
            "FFS は DCS World の専用サーバを常時運営しているコミュニティです。"
            "飛行訓練・合同作戦・シナリオミッションをマルチプレイで行っています。"
            "サーバの起動や集まりの連絡は Discord で流れます。"
        ),
        "en": (
            "FFS is a community running always-online dedicated DCS World servers "
            "for flight training, joint operations and scenario missions. "
            "Server starts and meet-ups are announced on Discord."
        ),
    },
    # 最上部のムービーの上。行動は Discord への参加の 1 つだけ。人数の行はサーバ一覧への移動
    "home_hero_cta": {"ja": "Discord に参加する", "en": "Join us on Discord"},
    "home_hero_live": {
        "ja": "稼働 {running} / {total} ・ 接続中 {players} 人",
        "en": "{running} of {total} servers up · {players} online",
    },
    "home_hero_pause": {"ja": "動画を止める", "en": "Pause video"},
    "home_hero_play": {"ja": "動画を再生", "en": "Play video"},
    "home_servers_title": {"ja": "サーバ", "en": "Servers"},
    "home_servers_meta": {
        "ja": "稼働 {running} / {total} ・ 接続中 {players} 人 ・ 取得 {age}",
        "en": "{running} of {total} running · {players} online · fetched {age}",
    },
    "home_servers_pending": {
        "ja": "サーバの情報をまだ取得していません。数秒後に再読み込みしてください。",
        "en": "Server info has not been fetched yet. Reload in a few seconds.",
    },
    "home_servers_error": {
        "ja": "サーバの情報を取得できません。稼働状況は Discord でも確認できます。",
        "en": "Server info is unavailable right now. Check Discord for server status.",
    },
    "home_servers_empty": {"ja": "登録されているサーバがありません。", "en": "No servers are registered."},
    "home_players": {"ja": "{n} 人", "en": "{n} online"},
    "home_password": {"ja": "パスワードあり", "en": "password required"},
    "home_link_status": {"ja": "負荷・気象を含む詳しい状況", "en": "Full status with load and weather"},
    "home_link_lb": {"ja": "リーダーボード", "en": "Leaderboard"},
    "home_link_tracks": {"ja": "リプレイ ({n} 件)", "en": "Replays ({n})"},
    "home_tools_dcs": {"ja": "DCS で使うツール", "en": "Tools for DCS"},
    "home_tools_apps": {"ja": "アプリとゲーム", "en": "Apps and games"},
    "home_tools_other": {"ja": "DCS 以外の個人プロジェクト", "en": "Personal projects outside DCS"},
    "home_new_tab": {"ja": "新しいタブで開く", "en": "opens in a new tab"},
    # ── お知らせ (news.html と Home の最新 3 件) ──
    "news_title": {"ja": "お知らせ", "en": "News"},
    "news_lead": {
        "ja": "サイトやサーバーの更新、不具合の修正などをお知らせします。",
        "en": "Updates to the site and servers, fixes, and other announcements.",
    },
    "news_empty": {"ja": "まだお知らせはありません。", "en": "No news yet."},
    "news_months_aria": {"ja": "月ごとに移動", "en": "Jump to a month"},
    "home_news_all": {"ja": "すべてのお知らせ", "en": "All news"},
    "home_card_gca_title": {
        "ja": "Web GCA — 管制コンソール",
        "en": "Web GCA — ATC Console",
    },
    "home_card_olympus_title": {
        "ja": "DCS Olympus — ブラウザ管制 / ユニット配置",
        "en": "DCS Olympus — Browser Control / Unit Placement",
    },
    "home_card_lt_title": {
        "ja": "Landing Teacher — 着陸/着艦レビュー",
        "en": "Landing Teacher — Landing/Trap Review",
    },
    "home_card_replays_title": {
        "ja": "リプレイダウンロード",
        "en": "Replay Downloads",
    },
    "home_card_gatchan_title": {
        "ja": "GATCHAN — 大判ポスターの分割印刷",
        "en": "GATCHAN — Tiled Poster Printing",
    },
    "home_card_komagire_title": {
        "ja": "こま切れ印刷 — PDFの小分け印刷",
        "en": "KOMAGIRE — Small-batch PDF Printing",
    },
    "home_card_dsv_title": {
        "ja": "DCS Skin Viewer — リバリー制作用 3D・UV ビューアー",
        "en": "DCS Skin Viewer — 3D/UV Viewer for Livery Painting",
    },
    "home_card_dms_title": {
        "ja": "DCS Mission Studio — 原本を残して編集するミッションエディター",
        "en": "DCS Mission Studio — Mission Editing That Keeps the Original",
    },
    "home_card_skyrunner_title": {
        "ja": "Sunset Skyrunner — ブラウザ・フライトゲーム",
        "en": "Sunset Skyrunner — Browser Flight Game",
    },
    "home_card_updates_title": {
        "ja": "ダウンロード — Windows アプリの配布",
        "en": "Downloads — Windows App Distribution",
    },
    # ── campaign_panel.html (キャンペーンの戦況) と Home の 1 行 ──
    # 文中の {n} {at} などは campaign.py かテンプレート側で str.format() に渡して埋める。
    "camp_title": {"ja": "いまの戦況", "en": "Current situation"},
    "camp_howto": {"ja": "遊び方", "en": "How to play"},
    "camp_none": {
        "ja": "戦況がまだ届いていません。キャンペーンのサーバーが動きはじめると、ここに出ます。",
        "en": "No campaign data yet. It will appear here once the campaign server is running.",
    },
    "camp_stale": {
        "ja": "{at} の戦況です。サーバーが止まっているか、再起動中です。",
        "en": "This is the situation as of {at} JST. The server is stopped or restarting.",
    },
    "camp_round": {"ja": "第 {n} ラウンド", "en": "Round {n}"},
    "camp_state_active": {"ja": "進行中", "en": "In progress"},
    "camp_state_decided": {"ja": "決着", "en": "Decided"},
    "camp_test": {"ja": "試験中", "en": "Testing"},
    "camp_side_blue": {"ja": "青", "en": "Blue"},
    "camp_side_red": {"ja": "赤", "en": "Red"},
    "camp_side_neutral": {"ja": "中立", "en": "Neutral"},
    "camp_points_caption": {"ja": "持っている拠点の点の合計", "en": "Total points of the bases held"},
    "camp_zones_held": {"ja": "拠点 {n} か所", "en": "Bases held: {n}"},
    "camp_lead": {"ja": "{side}が {n} 点リード", "en": "{side} leads by {n}"},
    "camp_tied": {"ja": "同点", "en": "Tied"},
    "camp_result_blue": {"ja": "青の勝ち", "en": "Blue won"},
    "camp_result_red": {"ja": "赤の勝ち", "en": "Red won"},
    "camp_result_draw": {"ja": "引き分け", "en": "Draw"},
    "camp_result_unjudged": {"ja": "判定なし", "en": "No result"},
    "camp_how_victory": {"ja": "主拠点を両方占領", "en": "Held both main bases"},
    "camp_how_timeout": {"ja": "締め切りの時点の点", "en": "Points at the deadline"},
    "camp_how_admin": {"ja": "運営が終了", "en": "Ended by an admin"},
    "camp_active_left": {"ja": "締め切りまであと {left}", "en": "{left} until the deadline"},
    "camp_active_over": {
        "ja": "締め切りを過ぎました。次のラウンドを待っています",
        "en": "Past the deadline, waiting for the next round",
    },
    "camp_decided_left": {"ja": "次のラウンドまであと {left}", "en": "Next round in {left}"},
    "camp_decided_over": {"ja": "次のラウンドを待っています", "en": "Waiting for the next round"},
    "camp_decided_morning": {
        "ja": "次のラウンドは朝 7:00 の再起動から始まります",
        "en": "The next round starts with the 07:00 JST restart",
    },
    "camp_left_hm": {"ja": "{h} 時間 {m} 分", "en": "{h} h {m} min"},
    "camp_left_m": {"ja": "{m} 分", "en": "{m} min"},
    "camp_left_lt1m": {"ja": "1 分未満", "en": "less than a minute"},
    "camp_ago_now": {"ja": "たった今", "en": "just now"},
    "camp_ago_min": {"ja": "{n} 分前", "en": "{n} min ago"},
    "camp_ago_hour": {"ja": "{n} 時間前", "en": "{n} h ago"},
    "camp_ago_day": {"ja": "{n} 日前", "en": "{n} d ago"},
    "camp_at": {"ja": "{at}", "en": "{at} JST"},
    "camp_bases": {"ja": "拠点", "en": "Bases"},
    "camp_hq": {"ja": "主拠点", "en": "Main base"},
    "camp_map_aria": {
        "ja": "拠点の位置関係の略図。同じ内容を一覧にも載せています。",
        "en": "Sketch map of the bases. The table has the same information.",
    },
    "camp_map_note": {
        "ja": "数字は点、二重の枠は主拠点。位置はおおよそです。",
        "en": "Numbers are points; a double outline is a main base. Positions are approximate.",
    },
    "camp_col_base": {"ja": "拠点", "en": "Base"},
    "camp_col_owner": {"ja": "持ち主", "en": "Held by"},
    "camp_col_points": {"ja": "点", "en": "Points"},
    "camp_col_since": {"ja": "いつから", "en": "Since"},
    "camp_events": {"ja": "最近の出来事", "en": "Recent events"},
    "camp_events_none": {"ja": "まだ出来事はありません。", "en": "Nothing has happened yet."},
    "camp_events_more": {"ja": "これより前の出来事 ({n} 件)", "en": "Earlier events ({n})"},
    "camp_event_started": {"ja": "第 {no} ラウンドが始まりました", "en": "Round {no} started"},
    "camp_event_decided": {"ja": "第 {no} ラウンドが決着: {result}", "en": "Round {no} decided: {result}"},
    "camp_event_captured": {"ja": "{to}が{zone}を占領", "en": "{to} captured {zone}"},
    "camp_event_lost": {"ja": "{was}が{zone}の守備を失い、中立に", "en": "{was} lost its garrison at {zone}, now neutral"},
    "camp_event_admin": {"ja": "運営の操作で{zone}が{was}から{to}に", "en": "Admin changed {zone} from {was} to {to}"},
    "camp_event_other": {"ja": "{zone}が{was}から{to}に", "en": "{zone} changed from {was} to {to}"},
    "camp_rounds": {"ja": "これまでのラウンド", "en": "Past rounds"},
    "camp_rounds_none": {"ja": "終わったラウンドの記録はまだありません。", "en": "No finished rounds recorded yet."},
    "camp_rounds_more": {"ja": "これより前のラウンド ({n} 回)", "en": "Earlier rounds ({n})"},
    "camp_col_round": {"ja": "ラウンド", "en": "Round"},
    "camp_col_result": {"ja": "結果", "en": "Result"},
    "camp_col_score": {"ja": "点 (青 – 赤)", "en": "Blue – Red"},
    "camp_col_ended": {"ja": "終了", "en": "Ended"},
    "camp_updated": {
        "ja": "更新: {ago} ({at})。30 秒ごとに読み直します。時刻は日本時間です。",
        "en": "Updated {ago} ({at}). Refreshes every 30 seconds. Times are JST.",
    },
    "camp_home": {"ja": "戦況", "en": "Campaign"},
    "camp_home_stale": {"ja": "{at} の戦況", "en": "Campaign as of {at} JST"},
    # ── leaderboard.html ──
    "lb_period": {"ja": "過去 30 日", "en": "Last 30 days"},
    "lb_error": {
        "ja": "Leaderboard 取得失敗: ",
        "en": "Failed to fetch leaderboard: ",
    },
    "lb_empty": {
        "ja": "データ蓄積待ち (戦闘ログがまだありません)",
        "en": "Waiting for data (no combat log yet)",
    },
    "lb_cat_playtime": {"ja": "飛行時間", "en": "Flight Time"},
    "lb_cat_air": {"ja": "空中目標撃破", "en": "Air Targets"},
    "lb_cat_ground": {"ja": "地上目標撃破", "en": "Ground Targets"},
    "lb_cat_airdef": {"ja": "対空 (SAM/AAA)", "en": "Air Defence (SAM/AAA)"},
    "lb_cat_pvp": {"ja": "PvP KD 比", "en": "PvP KD Ratio"},
    # ── tracks.html ──
    "tr_error": {"ja": "取得失敗: ", "en": "Fetch failed: "},
    "tr_unavailable": {
        "ja": "サーバが一時的に利用不可のためリストを取得できません。",
        "en": "This server is temporarily unavailable; the list cannot be fetched.",
    },
    "tr_empty": {
        "ja": "このサーバに保存されたリプレイはありません。",
        "en": "No replays saved on this server.",
    },
    # ── servers_panel.html ──
    "sp_error_upstream": {
        "ja": "DCSSB API に到達できません:",
        "en": "Cannot reach the DCSSB API:",
    },
    "sp_error_empty": {
        "ja": "サーバ情報が取得できませんでした。",
        "en": "No server information could be fetched.",
    },
    # ── fitbit_panel.html ──
    "fit_sleep_note": {
        "ja": "実睡眠 (覚醒除く)",
        "en": "Actual sleep (excludes awake time)",
    },
    # ── health.html live badge ──
    "health_loading": {"ja": "読み込み中", "en": "Loading"},
    "health_nodata": {"ja": "データなし", "en": "No data"},
    "health_failed": {"ja": "取得できません", "en": "Unavailable"},
    # "{min}" is replaced by the minute count in JS.
    "health_ago_min": {"ja": "{min} 分前", "en": "{min} min ago"},
    # ── health_dashboard.html (本人だけに出るダッシュボード) ──
    # 文中の {n} {date} などは health_dash.py が str.format() で埋める。
    "hd_title": {"ja": "ダッシュボード", "en": "Dashboard"},
    "hd_owner_only": {"ja": "本人のみ表示", "en": "Visible only to you"},
    "hd_range_label": {"ja": "期間", "en": "Range"},
    "hd_range": {"ja": "{n}日", "en": "{n} days"},
    "hd_failed": {
        "ja": "記録を取得できませんでした。少し待って再読み込みしてください。",
        "en": "Could not load the records. Please wait a moment and reload.",
    },
    "hd_empty": {"ja": "表示できる記録がまだありません。", "en": "No records to show yet."},
    "hd_group_activity": {"ja": "活動", "en": "Activity"},
    "hd_group_sleep": {"ja": "睡眠", "en": "Sleep"},
    "hd_group_heart": {"ja": "心臓の指標", "en": "Heart"},
    "hd_group_body": {"ja": "体の計測値", "en": "Body"},
    "hd_m_steps": {"ja": "歩数", "en": "Steps"},
    "hd_m_distance": {"ja": "移動距離", "en": "Distance"},
    "hd_m_active-energy-burned": {"ja": "活動消費カロリー", "en": "Active energy"},
    "hd_m_active-minutes": {"ja": "アクティブ時間", "en": "Active minutes"},
    "hd_m_exercise": {"ja": "運動 (自動検出を含む)", "en": "Exercise (incl. auto-detected)"},
    "hd_m_sedentary-period": {"ja": "座っていた時間", "en": "Sedentary time"},
    "hd_m_sleep": {"ja": "睡眠時間 (仮眠を含む)", "en": "Time asleep (incl. naps)"},
    "hd_m_daily-resting-heart-rate": {"ja": "安静時心拍数", "en": "Resting heart rate"},
    "hd_m_daily-heart-rate-variability": {"ja": "心拍変動 (HRV)", "en": "Heart rate variability"},
    "hd_m_active-zone-minutes": {"ja": "アクティブゾーン時間", "en": "Active zone minutes"},
    "hd_m_daily-vo2-max": {"ja": "VO2 Max (心肺機能)", "en": "VO2 max"},
    "hd_m_daily-oxygen-saturation": {"ja": "血中酸素 (SpO2)", "en": "Blood oxygen (SpO2)"},
    "hd_m_daily-respiratory-rate": {"ja": "呼吸数", "en": "Respiratory rate"},
    "hd_m_daily-sleep-temperature-derivations": {"ja": "睡眠時の皮膚温", "en": "Skin temperature (sleep)"},
    "hd_m_weight": {"ja": "体重", "en": "Weight"},
    "hd_m_body-fat": {"ja": "体脂肪率", "en": "Body fat"},
    "hd_unit_steps": {"ja": "歩", "en": "steps"},
    "hd_unit_km": {"ja": "km", "en": "km"},
    "hd_unit_kcal": {"ja": "kcal", "en": "kcal"},
    "hd_unit_min": {"ja": "分", "en": "min"},
    "hd_unit_bpm": {"ja": "bpm", "en": "bpm"},
    "hd_unit_ms": {"ja": "ms", "en": "ms"},
    "hd_unit_vo2": {"ja": "mL/kg/分", "en": "mL/kg/min"},
    "hd_unit_pct": {"ja": "%", "en": "%"},
    "hd_unit_brpm": {"ja": "回/分", "en": "br/min"},
    "hd_unit_degc": {"ja": "℃", "en": "°C"},
    "hd_unit_kg": {"ja": "kg", "en": "kg"},
    "hd_asof_partial": {"ja": "今日 (途中)", "en": "Today (so far)"},
    "hd_asof_today": {"ja": "今日", "en": "Today"},
    "hd_asof_yesterday": {"ja": "昨日", "en": "Yesterday"},
    "hd_last_record": {"ja": "この期間の記録なし (最後の記録 {date})", "en": "No records in this range (last on {date})"},
    "hd_none_in_range": {"ja": "この期間の記録なし", "en": "No records in this range"},
    "hd_no_record": {"ja": "記録なし", "en": "No record"},
    "hd_stat_avg": {"ja": "平均", "en": "Avg"},
    "hd_stat_min": {"ja": "最小", "en": "Min"},
    "hd_stat_max": {"ja": "最大", "en": "Max"},
    "hd_stages_title": {"ja": "睡眠ステージの内訳", "en": "Sleep stages"},
    "hd_sched_title": {"ja": "就寝と起床の時刻", "en": "Bedtime and wake-up time"},
    "hd_sched_note": {"ja": "その日の本睡眠", "en": "Main sleep of the day"},
    "hd_sched_tip": {"ja": "就寝 {bed} → 起床 {wake}", "en": "Bed {bed} → Up {wake}"},
    "hd_stage_deep": {"ja": "深い", "en": "Deep"},
    "hd_stage_light": {"ja": "浅い", "en": "Light"},
    "hd_stage_rem": {"ja": "レム", "en": "REM"},
    "hd_stage_unstaged": {"ja": "段階の記録なし", "en": "Unstaged"},
    "hd_stage_awake": {"ja": "覚醒", "en": "Awake"},
    "hd_zones_title": {"ja": "心拍ゾーン別の滞在時間", "en": "Time in heart rate zones"},
    "hd_zones_note": {"ja": "中程度以上。軽いゾーンは表に", "en": "Moderate and above; light is in the table"},
    "hd_zone_moderate": {"ja": "中程度", "en": "Moderate"},
    "hd_zone_vigorous": {"ja": "激しい", "en": "Vigorous"},
    "hd_zone_peak": {"ja": "ピーク", "en": "Peak"},
    "hd_zone_light": {"ja": "軽い (安静時を含む)", "en": "Light (incl. rest)"},
    "hd_zone_none": {"ja": "中程度以上の記録なし", "en": "Nothing at moderate or above"},
    "hd_zone_partial": {"ja": "今日は途中経過", "en": "Today so far"},
    "hd_zones_empty": {
        "ja": "この期間に、中程度以上の記録はありません。",
        "en": "No time at moderate or above in this period.",
    },
    "hd_zones_failed": {
        "ja": "心拍ゾーン別の内訳を取得できませんでした。少し待って再読み込みしてください。",
        "en": "Could not load the heart rate zone breakdown. Please wait a moment and reload.",
    },
    "hd_col_date": {"ja": "日付", "en": "Date"},
    "hd_col_bed": {"ja": "就寝", "en": "Bed"},
    "hd_col_wake": {"ja": "起床", "en": "Up"},
    "hd_table_show": {"ja": "表で見る", "en": "View as table"},
    "hd_table_partial": {"ja": "* 今日の値は途中経過", "en": "* Today's values are still accumulating"},
    # ── points.html (フライトボード) ──
    # 文中の {n} {rank} などは テンプレート側で str.format() に渡して埋める。
    "pt_title": {"ja": "フライトボード", "en": "Flight Board"},
    "pt_lead": {"ja": "階級は、空で掴め。", "en": "Earn your rank in the sky."},
    "pt_note": {
        "ja": (
            "部門ごとのリワードで決まる称号と順位です。数値は公開せず、"
            "順位と称号だけを表示します。"
        ),
        "en": (
            "Titles and ranks are decided by rewards in each department. "
            "Reward totals are not published; only ranks and titles are shown."
        ),
    },
    "pt_closing_fmt": {
        "ja": "今月のランキングは残り {n} {unit}",
        "en": "{n} {unit} left this month",
    },
    "pt_closing_today": {
        "ja": "今月のランキングは今日まで",
        "en": "Last day of this month",
    },
    # 部門ごとの記録のされ方。コマンド名とボタン名は FFS/points/README.md に合わせる。
    "pt_how_total": {
        "ja": "FFS のサーバーで飛ぶと、自動で記録が始まります。",
        "en": "Fly on an FFS server and your record starts automatically.",
    },
    "pt_how_host": {
        "ja": "coop告知に募集を投稿して開催すると記録されます。",
        "en": "Post a call in the COOP announcements and run the event to be recorded.",
    },
    "pt_how_lead": {
        "ja": "募集の「リード」ボタンか、ゲーム内の .coop lead で宣言して飛ぶと記録されます。",
        "en": "Use the Lead button on a COOP call, or .coop lead in game, then fly.",
    },
    "pt_how_coop": {
        "ja": "募集の「参加」ボタンか、ゲーム内の .coop join で宣言して飛ぶと記録されます。",
        "en": "Use the Join button on a COOP call, or .coop join in game, then fly.",
    },
    "pt_how_free": {
        "ja": "FFS のサーバーで飛ぶと、自動で記録されます。",
        "en": "Fly on an FFS server and it is recorded automatically.",
    },
    "pt_how_author": {
        "ja": "ゲーム内の .author で、動いているミッションの制作を宣言すると記録されます。",
        "en": "Use .author in game to declare the running mission as yours.",
    },
    "pt_period_label": {"ja": "期間", "en": "Period"},
    "pt_period_month": {"ja": "今月", "en": "This month"},
    "pt_period_season": {"ja": "今シーズン", "en": "This season"},
    "pt_period_all": {"ja": "累計", "en": "All time"},
    "pt_season_closing_fmt": {
        "ja": "今シーズンは残り {n} {unit}",
        "en": "{n} {unit} left this season",
    },
    "pt_season_closing_today": {
        "ja": "今シーズンは今日まで",
        "en": "Last day of this season",
    },
    "pt_season_card": {"ja": "シーズン {id}", "en": "Season {id}"},
    "pt_season_points": {"ja": "今シーズン {n} リワード", "en": "Rewards this season: {n}"},
    "pt_season_next": {
        "ja": "{medal} まであと {n} リワード",
        "en": "{n} more to {medal}",
    },
    "pt_season_top": {"ja": "最高のメダルを獲得済み", "en": "Highest medal reached"},
    "pt_season_none": {"ja": "メダルなし", "en": "No medal yet"},
    "pt_season_history": {"ja": "過去のメダル", "en": "Past medals"},
    "pt_medal_bronze": {"ja": "ブロンズ", "en": "Bronze"},
    "pt_medal_silver": {"ja": "シルバー", "en": "Silver"},
    "pt_medal_gold": {"ja": "ゴールド", "en": "Gold"},
    "pt_medal_platinum": {"ja": "プラチナ", "en": "Platinum"},
    "pt_dept_label": {"ja": "部門", "en": "Department"},
    "pt_dept_total": {"ja": "総合", "en": "Total"},
    "pt_dept_host": {"ja": "主催", "en": "Host"},
    "pt_dept_lead": {"ja": "フライトリード", "en": "Flight Lead"},
    "pt_dept_coop": {"ja": "COOP参加", "en": "COOP"},
    "pt_dept_free": {"ja": "フリーフライト", "en": "Free Flight"},
    "pt_dept_author": {"ja": "ミッション制作", "en": "Mission Author"},
    "pt_dept_hours": {"ja": "飛行時間", "en": "Flight Hours"},
    "pt_title_host": {"ja": "FFS 主催", "en": "FFS Host"},
    "pt_title_lead": {"ja": "FFS リード", "en": "FFS Flight Lead"},
    "pt_title_coop": {"ja": "FFS COOP参加", "en": "FFS COOP"},
    "pt_title_free": {"ja": "FFS フリーフライト", "en": "FFS Free Flight"},
    "pt_title_author": {"ja": "FFS ミッション制作", "en": "FFS Mission Author"},
    "pt_title_hours": {"ja": "FFS 飛行時間", "en": "FFS Flight Hours"},
    "pt_rank_name_1": {"ja": "二等空士", "en": "Airman 2nd Class"},
    "pt_rank_name_2": {"ja": "一等空士", "en": "Airman 1st Class"},
    "pt_rank_name_3": {"ja": "空士長", "en": "Leading Airman"},
    "pt_rank_name_4": {"ja": "三等空曹", "en": "Sergeant 3rd Class"},
    "pt_rank_name_5": {"ja": "二等空曹", "en": "Sergeant 2nd Class"},
    "pt_rank_name_6": {"ja": "一等空曹", "en": "Sergeant 1st Class"},
    "pt_rank_name_7": {"ja": "三等空尉", "en": "Second Lieutenant"},
    "pt_rank_name_8": {"ja": "二等空尉", "en": "First Lieutenant"},
    "pt_rank_name_9": {"ja": "一等空尉", "en": "Captain"},
    "pt_rank_name_10": {"ja": "三等空佐", "en": "Major"},
    "pt_rank_name_11": {"ja": "二等空佐", "en": "Lieutenant Colonel"},
    "pt_rank_name_12": {"ja": "一等空佐", "en": "Colonel"},
    "pt_rank_name_13": {"ja": "空将補", "en": "Major General"},
    "pt_rank_name_14": {"ja": "空将", "en": "Lieutenant General"},
    "pt_rank_name_15": {"ja": "航空幕僚長", "en": "Chief of Staff"},
    "pt_unit_time": {"ja": "回", "en": "time"},
    "pt_unit_times": {"ja": "回", "en": "times"},
    "pt_unit_day": {"ja": "日", "en": "day"},
    "pt_unit_days": {"ja": "日", "en": "days"},
    "pt_unit_hour": {"ja": "時間", "en": "hour"},
    "pt_unit_hours": {"ja": "時間", "en": "hours"},
    "pt_col_rank": {"ja": "順位", "en": "Rank"},
    "pt_col_name": {"ja": "パイロット", "en": "Pilot"},
    "pt_col_title": {"ja": "称号", "en": "Title"},
    "pt_board_empty": {
        "ja": "まだ誰も載っていません。最初の一人になれます。",
        "en": "Nobody here yet. The first spot is open.",
    },
    "pt_board_pending": {
        "ja": "ボードをまだ取得していません。数秒後に再読み込みしてください。",
        "en": "The board has not been fetched yet. Reload in a few seconds.",
    },
    "pt_board_error": {
        "ja": "ボードを取得できません。しばらくしてから再読み込みしてください。",
        "en": "The board is unavailable right now. Please reload later.",
    },
    "pt_login_failed": {
        "ja": "Discord ログインを完了できませんでした。時間をおいてもう一度お試しください。",
        "en": "Discord login could not be completed. Please try again later.",
    },
    "pt_me_title": {"ja": "あなたの状況", "en": "Your standing"},
    "pt_me_hint": {
        "ja": "Discord でログインすると、自分のリワード・称号・順位を確認できます。",
        "en": "Log in with Discord to see your rewards, titles and ranks.",
    },
    "pt_me_login": {"ja": "Discord でログイン", "en": "Log in with Discord"},
    "pt_me_logout": {"ja": "ログアウト", "en": "Log out"},
    "pt_me_name": {"ja": "DCS 名", "en": "DCS name"},
    "pt_me_discord_name": {"ja": "Discord 名", "en": "Discord name"},
    "pt_me_discord_only": {
        "ja": "DCS アカウントと未連携のため、Discord の実績だけを表示しています。DCS サーバーで .linkme を使うと、飛行の記録と一つにまとまります。",
        "en": "Only your Discord record is shown because no DCS account is linked. Use .linkme on the DCS server to combine it with your flights.",
    },
    "pt_me_not_linked": {
        "ja": "DCS サーバーで .linkme により Discord 連携してください。",
        "en": "Link your Discord account on the DCS server with .linkme.",
    },
    "pt_me_multiple_links": {
        "ja": "この Discord アカウントに複数の DCS アカウントが連携しているため、リワードを表示できません。記録は残っています。普段使っている DCS 名を運営に伝えて、連携を整理してもらってください。",
        "en": "Several DCS accounts are linked to this Discord account, so your rewards can't be shown. Your records are safe. Tell the FFS staff which DCS name you use so they can fix the link.",
    },
    "pt_link_none": {
        "ja": "DCS アカウントと連携すると、飛行の記録がここに表示され、称号のロールも付きます。",
        "en": "Link your DCS account to see your flights here and receive your title roles.",
    },
    "pt_link_start": {"ja": "DCS と連携", "en": "Link DCS account"},
    "pt_link_code_lead": {
        "ja": "DCS サーバーに入り、ゲーム内チャットで次のとおり入力してください。",
        "en": "Join a DCS server and enter this in the in-game chat.",
    },
    "pt_link_copy": {"ja": "コピー", "en": "Copy"},
    "pt_link_copied": {"ja": "コピーしました", "en": "Copied"},
    "pt_link_expires": {
        "ja": "有効期限: {at}（日本時間）。入力の後にこのページを開き直すと、記録が表示されます。",
        "en": "Valid until {at} JST. After entering it, reload this page to see your record.",
    },
    "pt_link_renew": {"ja": "期限を延ばす", "en": "Extend the deadline"},
    "pt_link_name_match": {
        "ja": "名前で自動連携しています。本人確認をすると確定します。別の人のアカウントなら運営へ連絡してください。",
        "en": "This account was linked automatically by name. Verify it to confirm the link. If it isn't yours, tell the FFS staff.",
    },
    "pt_link_verify": {"ja": "本人確認", "en": "Verify"},
    "pt_link_multiple": {
        "ja": "複数の DCS アカウントが連携しています。本人確認をすると、ゲームに入るアカウントだけが自分の記録になり、他のアカウントの実績は本人欄から外れます。",
        "en": "Several DCS accounts are linked. Once you verify, only the account you join the game with counts as yours, and the others leave this section.",
    },
    "pt_link_guild": {
        "ja": "連携には FFS の Discord への参加が必要です。参加してから、このページを開き直してください。",
        "en": "Linking requires joining the FFS Discord. Join, then reload this page.",
    },
    "pt_link_join": {"ja": "Discord に参加", "en": "Join the Discord"},
    "pt_link_failed": {
        "ja": "コードを発行できませんでした。時間をおいて、もう一度お試しください。",
        "en": "The code couldn't be issued. Please try again in a moment.",
    },
    "pt_link_retry": {"ja": "もう一度", "en": "Try again"},
    "pt_me_preparing": {
        "ja": "リワード集計の準備中です。しばらくしてから再読み込みしてください。",
        "en": "Rewards are being tallied. Reload in a little while.",
    },
    "pt_me_unavailable": {
        "ja": "リワード情報を取得できません。しばらくしてから再読み込みしてください。",
        "en": "Your rewards are unavailable right now. Please reload later.",
    },
    "pt_me_opted_out": {
        "ja": "称号と感謝投稿の公開を停止中です (/rewards_privacy)。",
        "en": "Public titles and thank-you posts are paused (/rewards_privacy).",
    },
    "pt_line_month": {"ja": "今月 {n} リワード", "en": "Rewards this month: {n}"},
    "pt_line_total": {"ja": "累計 {n} リワード", "en": "Rewards all time: {n}"},
    "pt_line_units": {"ja": "実績 {n} {unit}", "en": "{n} {unit} logged"},
    "pt_line_hours": {"ja": "飛行時間 {n} 時間", "en": "Flight time: {n} h"},
    "pt_no_title": {"ja": "称号なし", "en": "No title yet"},
    "pt_next_fmt": {
        "ja": "次の称号 {title} まであと {n} {unit}",
        "en": "{n} more {unit} to {title}",
    },
    "pt_top_title": {"ja": "最上位の称号を獲得済み", "en": "Highest title reached"},
    "pt_rank_none": {"ja": "未獲得", "en": "Not yet"},
    "pt_rank_fmt": {"ja": "{rank} 位 ({of} 人中)", "en": "#{rank} of {of}"},
    "pt_gap_fmt": {"ja": "上の順位に並ぶまであと {gap} リワード", "en": "{gap} more to tie the next rank"},
    "pt_gap_top": {"ja": "首位", "en": "1st place"},
    "pt_rank_month": {"ja": "今月の順位", "en": "Rank this month"},
    "pt_rank_all": {"ja": "累計の順位", "en": "Rank all time"},
}


def normalize(raw: str | None) -> str | None:
    if not raw:
        return None
    v = raw.strip().lower()
    return v if v in LANGS else None


def resolve_lang(request) -> str:
    """query param → cookie → Accept-Language → ja.

    query param は middleware が cookie 化するので次回以降も同じ言語になる。
    ブラウザの設定に ja も en も無い人 (ドイツ語だけ等) には en を出す。設定を
    送ってこない相手 (Google の巡回など) は ja のままにする。
    """
    lang = normalize(request.query_params.get("lang"))
    if lang:
        return lang
    lang = normalize(request.cookies.get(COOKIE_NAME))
    if lang:
        return lang
    header = request.headers.get("accept-language") or ""
    fallback = "ja"
    for part in header.split(","):
        tag = part.split(";")[0].strip().lower()
        if tag.startswith("en"):
            return "en"
        if tag.startswith("ja"):
            return "ja"
        if tag[:1].isalpha():
            fallback = "en"
    return fallback


def t(lang: str, key: str) -> str:
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    return entry.get(lang) or entry.get("ja") or key
