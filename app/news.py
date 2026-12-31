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
        "links": [{"href": "/guide", "ja": "...", "en": "..."}],   # 任意。英語版が別 URL なら "href_en"
    }

本文はそのまま文字として出す (HTML は書けない)。リンクは links に書く。
書き間違いがあってもサイトは落とさず、その記事を飛ばすだけにする。形の検査は
tests/test_news.py が行うので、記事を足したら必ずテストを流す。
公開リポジトリなので、LAN のアドレス・ホスト名・メンバーの個人名は書かない。

DCS の更新のお知らせは、Bot (ffs_dcsupdate プラグイン) が下書きを作り、管理者が Discord で
公開したものを GET /news/published で出す。サイトはそれを 60 秒ごとに読み (main.py の
news_cache)、ITEMS と合わせて並べる (remote_items・entries)。これからの DCS の更新はここに
手で書かない (二重になる)。ただし /ffs dcsupdate を通らずに更新したときは手で書く。
設計は FFS 側の FFS_DCS_NEWS_AUTOPOST_DESIGN.md。
"""
from __future__ import annotations

import logging
import re
from datetime import date

log = logging.getLogger(__name__)

# 区分の表示名。色は付けず文字だけで示す (style.css の方針: 色は状態と陣営だけ)
CATEGORIES: dict[str, dict[str, str]] = {
    "server": {"ja": "サーバー", "en": "Servers"},      # DCS の版、サーバーの開設、サーバーに入れた拡張
    "tool": {"ja": "ツール", "en": "Tools"},           # DCS と一緒に使う Web のツール (GCA、CastTAC など)
    "fix": {"ja": "不具合", "en": "Fix"},              # 利用者に影響した不具合と、その修正
    "community": {"ja": "コミュニティ", "en": "Community"},  # リワード、COOP、Discord
    "site": {"ja": "サイト", "en": "Site"},            # このサイトのページや見た目
    "app": {"ja": "アプリ", "en": "Apps"},             # 配布しているアプリやゲーム、DCS 以外の個人プロジェクト
}

_MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December")

ITEMS: list[dict] = [
    {
        "id": "2027-01-01-campaign-tactical-commander",
        "date": "2027-01-01",
        "category": "server",
        "title": {
            "ja": "キャンペーンに Tactical Commander の枠を足し、守備の並べ方を変えました",
            "en": "The campaign now has Tactical Commander slots, and garrisons are laid out differently",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」に、Tactical Commander の枠を両陣営に 4 つずつ足しました。DCS: Combined Arms を持っている人なら、誰でも入れます。"
                "F10 の地図で味方の地上部隊を選んで動かしたり、車両を自分で運転したりできます。指示を出さない部隊は、今までどおり AI が動かします。",
                "拠点の守備は、大きな弧や輪に並べるのをやめ、防空・戦車・歩兵戦闘車などの組に分けて、別々の場所に置くようにしました (守備の少ない拠点では 1 組です)。なるべく平らで開けた所を選びます。"
                "車両の種類と数は同じですが、いる場所は前と変わっています。",
                "攻撃部隊と補給の車列は、飛行場の滑走路をなるべく避ける道順にしました。滑走路の上で壊れると、残骸が片付くまで AI の機体が離着陸できなくなるためです。"
                "うまく避けられるかは、まだ確かめている途中です。撃ち合いになると、滑走路に入ることもあります。",
                "どれも試験中です。Tactical Commander は、人が入って動かすのはこれからなので、うまく動かせない部隊があるかもしれません。"
                "車両が滑走路に入る、守備が建物や木に埋まっているなど、気づいたことがあれば、Discord の pvpve-chat で教えてください。",
            ],
            "en": [
                "\"FFS Campaign test\", the PvPvE campaign we are testing, now has 4 Tactical Commander slots on each side, open to anyone who owns DCS: Combined Arms. "
                "Pick friendly ground units on the F10 map and give them orders, or drive a vehicle yourself. AI still runs every unit you do not give orders to.",
                "Garrisons used to stand in one big arc or ring. They are now split into groups, such as air defenses, tanks and IFVs, that stand in separate places, on flat, open ground where possible (a small garrison forms a single group). "
                "The types and numbers of vehicles are the same, but they are no longer where they used to be.",
                "Attack groups and supply convoys now take routes that keep off airbase runways where possible, because a wreck on a runway stops AI aircraft from taking off and landing until it is cleared. "
                "We are still checking how well this works, and vehicles may still end up on a runway during a fight.",
                "All of this is still being tested. Nobody has played from the Tactical Commander slots yet, so some units may not respond properly. "
                "If vehicles drive onto a runway, a garrison is stuck in buildings or trees, or anything else looks odd, please tell us in pvpve-chat on Discord.",
            ],
        },
        "links": [
            {"href": "/campaign#commander", "ja": "Tactical Commander でできること", "en": "What a Tactical Commander can do"},
        ],
    },
    {
        "id": "2026-12-30-web-gca-scope",
        "date": "2026-12-30",
        "category": "tool",
        "title": {
            "ja": "Web GCA の機体の向きを直し、距離を対数表示にしました",
            "en": "Web GCA: aircraft headings fixed, logarithmic range added",
        },
        "body": {
            "ja": [
                "GCA と LSO のスコープで、滑走路によって機体の記号が違う方を向いていた不具合を直しました。"
                "方位スコープでは滑走路に対する機首の向き、仰角スコープでは上昇・降下の向きを指します。",
                "GCA の距離は、実物の PAR と同じように、接地点に近いほど大きく見える対数目盛りになりました。"
                "前の表示のままのときは、ページを再読み込みしてください。",
            ],
            "en": [
                "On the GCA and LSO scopes, aircraft symbols pointed the wrong way on some runways. "
                "This is fixed: the azimuth scope now shows the nose direction relative to the runway, "
                "and the elevation scope shows climb or descent.",
                "GCA range is now logarithmic, like a real PAR, so the last miles before touchdown appear larger. "
                "If you still see the old display, reload the page.",
            ],
        },
        "links": [
            {"href": "/gca/", "ja": "Web GCA", "en": "Web GCA"},
        ],
    },
    {
        "id": "2026-12-30-campaign-tasks-fighters",
        "date": "2026-12-30",
        "category": "server",
        "title": {
            "ja": "キャンペーンに任務の案内を足し、敵の AI の戦闘機の出方を変えました",
            "en": "The campaign now suggests tasks, and enemy AI fighters work differently",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」で、出撃して 20〜50 秒たつと、乗っている機体に合う任務が 2 つまで画面に出るようにしました。"
                "敵の攻撃部隊を止める、攻撃を受けている拠点を守る、兵や物資を運ぶなど、いま味方の役に立つ仕事を、方位と距離つきで出します。"
                "受ける操作は要りません。F10 の「FFS Campaign」→「任務」で、いつでも見直せます。",
                "敵の AI の戦闘機は、前線の近くの上空を守り、レーダーで見つけた飛行機へ向かってくるようになりました。あなたの陣営に戦闘機に乗っている人がいる間だけ、2 機ずつ飛行場から離陸してきます。"
                "攻撃機や練習機、輸送機、ヘリだけのときは出ません。",
                "どちらも試験中です。任務の内容がおかしい、敵機が強すぎる・弱すぎるなど、気づいたことがあれば、Discord の pvpve-chat で教えてください。",
            ],
            "en": [
                "In \"FFS Campaign test\", the PvPvE campaign we are testing, you now see up to two tasks that suit your aircraft 20 to 50 seconds after you spawn. "
                "They are jobs that help your side right now, such as stopping an enemy attack group, defending a base under attack, or carrying troops and supplies, each with a bearing and range. "
                "There is nothing to accept, and you can check them any time under F10 → \"FFS Campaign\" → \"Tasks\".",
                "Enemy AI fighters now guard the sky near the front and come for airplanes their radar picks up. They take off from their airbases in pairs, but only while someone on your side is flying a fighter. "
                "None come if your side has only attack aircraft, trainers, transports and helicopters.",
                "Both are still being tested. If a task makes no sense, the fighters feel too strong or too weak, or anything else looks odd, please tell us in pvpve-chat on Discord.",
            ],
        },
        "links": [
            {"href": "/campaign#menu", "ja": "任務の見方", "en": "How tasks work"},
            {"href": "/campaign#fighters", "ja": "敵の AI の戦闘機の決まり", "en": "How enemy AI fighters behave"},
        ],
    },
    {
        "id": "2026-12-29-campaign-heli-supply",
        "date": "2026-12-29",
        "category": "server",
        "title": {
            "ja": "キャンペーンで、ヘリの物資で拠点の守備を直せるようにしました",
            "en": "In the campaign, helicopter supplies can now repair a base's garrison",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」で、輸送ヘリの物資を味方の拠点に降ろすと、減った守備を直せるようにしました。"
                "これまでは、守備を 1 部隊増やすことしかできませんでした。",
                "味方の拠点で「物資を積む」と、守備の足りない拠点と、足りない両数が画面に出ます。別の拠点へ運んで降ろすと、戦闘車両が 1 回に 4 両まで、合わせて 8 両まで戻ります (主拠点を除く)。"
                "残っていた車両の傷と弾も元に戻ります。補給の車列が来ない、前線でない拠点も直せます。",
                "拠点の周りと道の上に残る、壊れた車両と機体の残骸も、順に片付くようになりました。目の前で消えることがありますが、不具合ではありません。",
                "どちらも試験中です。物資を降ろせない、守備がおかしな所に出るなど、気づいたことがあれば、Discord の pvpve-chat で教えてください。",
            ],
            "en": [
                "In \"FFS Campaign test\", the PvPvE campaign we are testing, supplies unloaded from a transport helicopter at a friendly base can now replace the vehicles its garrison has lost. "
                "Until now, they could only add one more group.",
                "Choose \"Load supplies\" at a friendly base and the screen shows which bases are short of vehicles, and by how many. Fly to a different base and unload, and up to 4 combat vehicles come back per delivery, up to 8 in total (main bases excluded). "
                "The surviving vehicles are repaired and rearmed as well. This also works at bases behind the front line, where supply convoys do not go.",
                "Wrecks of vehicles and aircraft around bases and on the roads are now cleared away bit by bit. If one vanishes in front of you, that is not a bug.",
                "Both are still being tested, so if you cannot unload supplies, a garrison appears somewhere strange, or anything else looks odd, please tell us in pvpve-chat on Discord.",
            ],
        },
        "links": [
            {"href": "/campaign#heli", "ja": "ヘリでの輸送の決まり", "en": "How helicopter transport works"},
        ],
    },
    {
        "id": "2026-12-29-long-uptime-fps-fixed",
        "date": "2026-12-29",
        "category": "fix",
        "title": {
            "ja": "長く動かしたサーバーの FPS が下がる件を、全サーバーで直しました",
            "en": "Fixed on every server: FPS dropping after many hours of uptime",
        },
        "body": {
            "ja": [
                "起動から 12 時間ほどたつと FPS が下がっていく件 (12 月 27 日のお知らせ) を直した部品を、29 日の午前にすべてのサーバーへ入れました。",
                "先に試した Server 5 では、23 時間動かしても平均 118 FPS のままでした。前は同じころに 50 台まで落ちていました。"
                "ただ、試した間にいたのは最大 3 人で、人が多い日に長く動かしたときのことはまだ確かめていません。重くなったと感じたら、Discord で教えてください。",
                "入れ替えのため、29 日の 10 時台に、動いていたサーバーを 1 回 1〜4 分ほど止めました。Server 1 と 2 は 2 回です。どれも誰もいない時間です。",
            ],
            "en": [
                "On the morning of December 29 (JST), every server got the corrected component for the problem we posted about on December 27, where FPS started to drop about 12 hours after launch.",
                "On Server 5, where we tried it first, FPS still averaged 118 after 23 hours. Before the fix it had sunk to the 50s by that point. "
                "No more than 3 players were on during that test, though, so we have not yet seen how a long run goes on a busy day. If a server feels slow, please tell us on Discord.",
                "To swap the component, we stopped each running server for about 1 to 4 minutes between 10:00 and 11:00 on the 29th, and Servers 1 and 2 twice. Nobody was on at the time.",
            ],
        },
        "links": [
            {"href": "/known-issues#wine-heap-free-list-uptime", "ja": "原因と直し方の記録 (Known Issues)", "en": "What went wrong and how we fixed it (Known Issues)"},
            {"href": "/news#2026-12-27-long-uptime-fps", "ja": "12 月 27 日のお知らせ", "en": "The December 27 post"},
        ],
    },
    {
        "id": "2026-12-28-campaign-supply",
        "date": "2026-12-28",
        "category": "server",
        "title": {
            "ja": "キャンペーンに、補給の車列・早期警戒レーダー・占領に手を貸した人への点を入れました",
            "en": "The campaign now has supply convoys, early warning radars, and points for helping to take a base",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」に、12 月 28 日の夜の更新で、補給の車列を入れました。"
                "前線の拠点の守備が大きく減ると、隣の味方の拠点からトラック 4 台と護衛 2 両が道路を走って向かい、守備を直します。敵も同じです。",
                "味方の車列は、上から守ってください。敵の車列を落とせば、その便では守備が直りません。"
                "敵の補給の車列は地図に出ないので、守備を減らした拠点へ向かう道で探します。",
                "両陣営の主拠点には、早期警戒レーダーも 1 基ずつ置きました。GCI で、これまでより遠くの敵機が分かります。壊されると、約 60 分後に再建されるまで見える範囲が狭くなります。",
                "あわせて、拠点が味方のものになったとき、そこの地上の敵を倒すか兵を降ろして手を貸した人にも、点が付くようにしました。"
                "試験中なので、車列がおかしな所で止まるなど、気づいたことがあれば、Discord の pvpve-chat で教えてください。",
            ],
            "en": [
                "As of the update on the evening of December 28 (JST), \"FFS Campaign test\", the PvPvE campaign we are testing, has supply convoys. "
                "When the garrison of a frontline base has taken heavy losses, 4 trucks and 2 escorts drive there by road from a neighboring friendly base and rebuild it. The enemy does the same.",
                "Cover your own convoys from above. If you destroy an enemy convoy, that delivery will not repair the garrison. "
                "Enemy supply convoys are not shown on the map, so look for them on the roads to the bases whose garrisons you have thinned out.",
                "Each side also has an early warning radar at its main base, so GCI can report enemy aircraft from farther away than before. If the radar is destroyed, coverage shrinks until it is rebuilt about 60 minutes later.",
                "You also get points when your side takes a base, if you helped by destroying ground enemies there or unloading troops for it. "
                "This is still being tested, so if you see a convoy stuck somewhere or anything else odd, please tell us in pvpve-chat on Discord.",
            ],
        },
        "links": [
            {"href": "/campaign#supply", "ja": "補給の車列の決まり", "en": "How supply convoys work"},
            {"href": "/campaign#funds", "ja": "点の目安と決まり", "en": "Points and how funds work"},
        ],
    },
    {
        "id": "2026-12-28-campaign-economy",
        "date": "2026-12-28",
        "category": "server",
        "title": {
            "ja": "キャンペーンで、飛行の戦果が陣営の資金になるようにしました",
            "en": "Campaign sorties now earn funds for your side",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」に、12 月 28 日の朝の再起動で、戦果と資金を入れました。"
                "敵を倒すか、ヘリで兵や物資を運ぶと点が付き、味方の拠点に降りて 10 秒ほど止まると、陣営の資金に入ります。"
                "その前に落とされたり脱出したりすると、その飛行の分は失います。",
                "資金は、持っている拠点からも少しずつ入ります。120 たまると、80 を使って AI の攻撃部隊がもう 1 つ、自動で出ます。"
                "今の飛行の点は F10 の「自分」、味方の資金は「戦況」で見られます。敵の資金は見えません。",
                "あわせて、拠点の点のうち、ステパンツミンダ前哨を 1 から 3 にしました。"
                "試験中なので、点の付き方がおかしければ、Discord の pvpve-chat で教えてください。",
            ],
            "en": [
                "As of the restart on the morning of December 28 (JST), \"FFS Campaign test\", the PvPvE campaign we are testing, has points and side funds. "
                "You get points for destroying enemies and for delivering troops or supplies by helicopter. Land at a friendly base and stay stopped for about 10 seconds, and they go into your side's funds. "
                "If you are shot down or eject before that, you lose the points from that sortie.",
                "The bases your side holds also bring in funds a little at a time. When the funds reach 120, 80 is spent to send out one more AI attack group automatically. "
                "In the F10 menu, \"Me\" shows the points for this sortie and \"Situation\" shows your side's funds. You cannot see the enemy's funds.",
                "Holding Stepantsminda Outpost now counts for 3 points at the deadline instead of 1. "
                "This is still being tested, so if the points you get look wrong, please tell us in pvpve-chat on Discord.",
            ],
        },
        "links": [
            {"href": "/campaign#funds", "ja": "点の目安と決まり", "en": "Points and how funds work"},
        ],
    },
    {
        "id": "2026-12-28-campaign-status",
        "date": "2026-12-28",
        "category": "site",
        "title": {
            "ja": "キャンペーンの戦況を、このサイトで見られるようにしました",
            "en": "You can now follow the campaign on this site",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」の今の戦況を、キャンペーンのページの先頭に載せました。"
                "青と赤の点、締め切りまでの時間、どの拠点をどちらが持っているかが、ゲームに入らなくても分かります。",
                "いない間に持ち主が変わった拠点と、これまでのラウンドの勝敗も見られます。ページを開いておけば、30 秒ごとに新しくなります。"
                "トップページのサーバの一覧にも、点と残り時間を出します。",
                "載せるのは、ゲームの中で両陣営に見えている内容だけです。部隊の位置や数は出しません。",
            ],
            "en": [
                "The campaign page now opens with the current situation on \"FFS Campaign test\", the PvPvE campaign we are testing. "
                "You can see the points for Blue and Red, the time left until the deadline and who holds each base without joining the game.",
                "It also lists the bases that changed hands while you were away and the results of past rounds. Leave the page open and it refreshes every 30 seconds. "
                "The server list on the home page shows the points and the time left as well.",
                "Only what both sides can already see in the game is shown. Unit positions and numbers are not.",
            ],
        },
        "links": [
            {"href": "/campaign", "ja": "いまの戦況", "en": "Current situation"},
            {"href": "/campaign#howto", "ja": "キャンペーンの遊び方", "en": "How to play the campaign"},
        ],
    },
    {
        "id": "2026-12-27-long-uptime-fps",
        "date": "2026-12-27",
        "category": "fix",
        "title": {
            "ja": "長く動かしたサーバーの FPS が下がる原因が分かり、直した版を試しています",
            "en": "We found why FPS drops on long-running servers, and are testing a fix",
        },
        "body": {
            "ja": [
                "FFS Campaign test と Server 5 で、起動から 12 時間ほどたつと FPS が下がりはじめ、23 時間後には 50 台まで落ちることがありました。誰もいなくても起きます。"
                "DCS を動かしている Wine のメモリの管理が、長く動かすほど遅くなるのが原因です。9 月 4 日の修正では起こりにくくなっただけで、直りきっていませんでした。",
                "直した部品を、12 月 27 日の夜から Server 5 で試しています。長く動かしても FPS が下がらないことを確かめてから、ほかのサーバーにも入れます。"
                "それまでは、毎朝の再起動で FPS は元に戻ります。",
                "作業のため、27 日の夜に FFS Campaign test を 10 分ほど、Server 5 を何度も止めました。どちらも誰もいない時間です。",
            ],
            "en": [
                "On FFS Campaign test and Server 5, FPS started to drop about 12 hours after launch and could sink to the 50s after 23 hours, even with nobody on. "
                "The cause is how Wine, which runs DCS, manages memory: it gets slower the longer DCS keeps running. The September 4 fix made this less likely but did not cure it.",
                "Since the evening of December 27 (JST) we have been testing a corrected component on Server 5. Once we have confirmed that FPS holds up over a long run, the other servers will get it too. "
                "Until then, the daily morning restart brings FPS back.",
                "For this work we stopped FFS Campaign test for about 10 minutes and Server 5 repeatedly on the evening of the 27th, all while nobody was on.",
            ],
        },
        "links": [
            {"href": "/known-issues#wine-heap-free-list-uptime", "ja": "原因と直し方の記録 (Known Issues)", "en": "What went wrong and how we are fixing it (Known Issues)"},
            {"href": "/news#2026-09-04-olympus-fps-fix", "ja": "9 月 4 日の修正", "en": "The September 4 fix"},
        ],
    },
    {
        "id": "2026-12-26-campaign-guide",
        "date": "2026-12-26",
        "category": "server",
        "title": {
            "ja": "キャンペーンの遊び方を載せ、敵の車列と GCI の常時表示を足しました",
            "en": "Campaign guide added, plus enemy convoys and an always-on GCI picture",
        },
        "body": {
            "ja": [
                "試験中の PvPvE キャンペーン「FFS Campaign test」の遊び方を、このサイトに載せました。Discord の pvpve-案内にも同じ内容があります。",
                "あわせて、サーバーを新しい版にしました。拠点へ向かう敵の車列が F10 の地図とメニューに出ます。"
                "GCI の敵機の一覧を、画面に出したままにできます。敵の AI の戦闘機は、空中に現れるのではなく、主拠点の飛行場から離陸してきます。"
                "ブルズアイは、両陣営ともステパンツミンダ前哨にしました。",
            ],
            "en": [
                "This site now has a guide to \"FFS Campaign test\", the PvPvE campaign we are testing. The same guide (in Japanese) is in pvpve-案内 on Discord.",
                "The server has also moved to a new version. Enemy convoys heading for a base now show up on the F10 map and in the menu. "
                "You can keep the GCI list of enemy aircraft on screen. Enemy AI fighters now take off from their main base instead of appearing in the air. "
                "Bullseye is now Stepantsminda Outpost for both sides.",
            ],
        },
        "links": [
            {"href": "/campaign", "ja": "キャンペーンの遊び方", "en": "How to play the campaign"},
            {"href": "/guide#connect", "ja": "接続のしかた (ガイド)", "en": "How to connect (guide)"},
        ],
    },
    {
        "id": "2026-12-24-server4-mod-removed",
        "date": "2026-12-24",
        "category": "server",
        "title": {
            "ja": "Server 4 から日本マップの MOD を外しました",
            "en": "Japan map MOD removed from Server 4",
        },
        "body": {
            "ja": [
                "Server 4 に入れていた日本マップの MOD を外しました。これからは MOD なしで入れます。"
                "Server 5 と同じく、必要なときに起動して自由に使えるサーバーです。",
            ],
            "en": [
                "The Japan map MOD has been removed from Server 4, so you no longer need it to join. "
                "Like Server 5, it is now a free-use server you start when you need it.",
            ],
        },
    },
    {
        "id": "2026-12-23-olympus-2-1-0",
        "date": "2026-12-23",
        "category": "server",
        "title": {
            "ja": "DCS Olympus を v2.1.0 に更新しました",
            "en": "DCS Olympus updated to v2.1.0",
        },
        "body": {
            "ja": [
                "12 月 22 日の夜から 23 日の未明にかけて、Server 1〜5 と FFS Campaign test の DCS Olympus を v2.0.5 から v2.1.0 に更新しました。"
                "セキュリティの修正が中心の更新で、URL と使い方はこれまでと同じです。",
                "更新のため、Server 1・2 と FFS Campaign test を、誰もいない時間にそれぞれ 1 分ほど止めました。",
            ],
            "en": [
                "Overnight from December 22 to 23 (JST), DCS Olympus on Servers 1–5 and FFS Campaign test was updated from v2.0.5 to v2.1.0. "
                "It is mainly a security update; the URLs and the way you use it are the same as before.",
                "For the update, Servers 1 and 2 and FFS Campaign test were each stopped for about a minute while nobody was on.",
            ],
        },
        "links": [
            {"href": "/guide#olympus", "ja": "Olympus の使い方 (ガイド)", "en": "How to use Olympus (guide)"},
            {"href": "https://github.com/Pax1601/DCSOlympus/releases/tag/v2.1.0", "ja": "v2.1.0 の変更点 (GitHub、英語)", "en": "v2.1.0 release notes (GitHub)"},
        ],
    },
    {
        "id": "2026-12-19-servers-4-5-campaign",
        "date": "2026-12-19",
        "category": "server",
        "title": {
            "ja": "Server 4・5 と、キャンペーンの試験サーバーをガイドに載せました",
            "en": "Servers 4 and 5 and the campaign test server are now in the guide",
        },
        "body": {
            "ja": [
                "ガイドに Server 4・5 と「FFS Campaign test」を足しました。"
                "接続先と、SRS・LotATC・Tacview のポート、Olympus の URL が載っています。",
                "Server 4 は、日本マップの MOD を試すサーバーです。入るには同じ MOD が要ります。"
                "Server 5 は、必要なときに起動して自由に使えるサーバーです。",
                "FFS Campaign test は、青と赤に分かれて拠点を取り合う PvPvE キャンペーンの試験サーバーです。"
                "遊び方は Discord の「FFS Dynamic PvPvE」カテゴリーの pvpve-案内にあります。試験中なので、仕様は予告なく変わります。",
                "Web GCA・Sneaker・CastTAC・Landing Teacher も、この 3 つのサーバーで使えます。",
            ],
            "en": [
                "The guide now lists Servers 4 and 5 and \"FFS Campaign test\": "
                "connection details, SRS, LotATC and Tacview ports, and the Olympus URLs.",
                "Server 4 is for trying a Japan map MOD; you need the same MOD to join. "
                "Server 5 is a free-use server you start when you need it.",
                "FFS Campaign test is the test server for a PvPvE campaign where Blue and Red fight over bases. "
                "How to play is in pvpve-案内 under the \"FFS Dynamic PvPvE\" category on Discord. "
                "It is still being tested, so things may change without notice.",
                "Web GCA, Sneaker, CastTAC and Landing Teacher work with these three servers as well.",
            ],
        },
        "links": [
            {"href": "/guide#connect", "ja": "接続のしかた (ガイド)", "en": "How to connect (guide)"},
            {"href": "/guide#olympus", "ja": "Olympus の URL (ガイド)", "en": "Olympus URLs (guide)"},
        ],
    },
    {
        "id": "2026-12-13-memory-64gb",
        "date": "2026-12-13",
        "category": "server",
        "title": {
            "ja": "サーバーのメモリを 64GB に増やしました",
            "en": "Server memory upgraded to 64 GB",
        },
        "body": {
            "ja": [
                "DCS のサーバー機（Gen2）にメモリを 32GB 足して、合計 64GB になりました。"
                "足したメモリは、キムチさんからおさがりでいただいたものです。ありがとうございます！",
                "これで、いくつものサーバーを同時に動かしても余裕ができました。"
                "作業のため、12 月 13 日の 1 時 40 分ごろから 2 時 45 分ごろまで、DCS のサーバーとこのサイトが止まっていました。",
            ],
            "en": [
                "We added 32 GB of memory to the DCS server machine (Gen2), for 64 GB in total. "
                "The added memory is a hand-me-down from Kimchi. Thank you!",
                "This leaves room to run several servers at the same time. "
                "For the work, the DCS servers and this site were down from about 1:40 to 2:45 a.m. JST on December 13.",
            ],
        },
    },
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
                "今回から、更新は Discord のコマンドで行うようになり、全サーバーが止まるのは 2 分半ほどで済みました。"
                "これからは、新しい版が出ると、全サーバーが無人のときに自動で更新します。",
            ],
            "en": [
                "All servers now run DCS 2.9.33.31054.1. "
                "You can't join with a different version, so please update your DCS as well.",
                "Updates are now run from a Discord command, and this one took the servers down for only about two and a half minutes. "
                "From now on, when a new version comes out, the servers update themselves while nobody is online.",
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
        "category": "tool",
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
    {
        "id": "2026-11-01-rewards-dcs-link",
        "date": "2026-11-01",
        "category": "community",
        "title": {
            "ja": "リワードのページから DCS との連携を始められるようにしました",
            "en": "Link your DCS account from the Rewards page",
        },
        "body": {
            "ja": [
                "Discord でログインした本人欄に「DCS と連携」のボタンを置きました。"
                "表示されたコードを使い、ゲーム内のチャットで .linkme を打つと連携が終わります。"
                "連携していない DCS での実績も、本人欄で見られるようにしました。",
            ],
            "en": [
                "Your own panel (after signing in with Discord) now has a Link DCS account button. "
                "Use the code it shows with .linkme in the in-game chat to finish linking. "
                "Your panel also shows records from DCS accounts that are not linked yet.",
            ],
        },
        "links": [
            {"href": "/rewards", "ja": "リワード", "en": "Rewards"},
        ],
    },
    {
        "id": "2026-10-31-rewards-login",
        "date": "2026-10-31",
        "category": "community",
        "title": {
            "ja": "リワードのページで、自分の称号と次の称号までの残りが見られるようになりました",
            "en": "See your own titles and what's left to the next one on the Rewards page",
        },
        "body": {
            "ja": [
                "リワードのページに Discord でログインすると、部門ごとの称号や、次の称号までの残りが本人にだけ表示されます。"
                "ほかの人に見えるのは、これまでどおり順位と称号だけです。",
            ],
            "en": [
                "Sign in to the Rewards page with Discord to see your titles in each department and how far you are from the next one. "
                "Only you can see this; everyone else still sees just ranks and titles.",
            ],
        },
        "links": [
            {"href": "/rewards", "ja": "リワード", "en": "Rewards"},
        ],
    },
    {
        "id": "2026-10-30-rewards",
        "date": "2026-10-30",
        "category": "community",
        "title": {
            "ja": "リワードを始めました",
            "en": "Introducing Rewards",
        },
        "body": {
            "ja": [
                "FFS での活動を部門ごとに記録し、称号を付ける仕組みです。"
                "部門は COOP の主催・フライトリード・COOP 参加・フリーフライト・ミッション制作の 5 つで、"
                "FFS のサーバーで飛ぶと自動で記録が始まります。",
                "フライトボードには順位・名前・称号だけを出し、数値は公開しません。称号は Discord のロールにもなります。",
            ],
            "en": [
                "Rewards records what you do on FFS in five departments and gives you titles for it: "
                "COOP host, flight lead, COOP participant, free flight and mission making. "
                "Flying on an FFS server starts your record automatically.",
                "The Flight Board shows only ranks, names and titles, never the numbers behind them. Titles also become Discord roles.",
            ],
        },
        "links": [
            {"href": "/rewards", "ja": "フライトボード", "en": "Flight Board"},
        ],
    },
    {
        "id": "2026-10-28-home-servers-wakaba",
        "date": "2026-10-28",
        "category": "site",
        "title": {
            "ja": "Home をサーバー一覧から始め、明るい「若葉」の見た目を足しました",
            "en": "Server list first on Home, and a new light Wakaba theme",
        },
        "body": {
            "ja": [
                "Home の先頭に、各サーバーの状態・ミッション・人数・接続先を 1 行ずつ並べました。"
                "ツールの紹介は 3 つの区分の短い一覧にまとめました。",
                "あわせて、明るい「若葉」の見た目を足して既定にし、右上で暗い「墨」と切り替えられるようにしました。",
            ],
            "en": [
                "Home was changed to open with one line per server: status, mission, players and address. "
                "The tool cards became short lists in three groups.",
                "We also added a light Wakaba theme and made it the default; switch between it and the dark theme at the top right.",
            ],
        },
        "links": [
            {"href": "/", "ja": "Home", "en": "Home"},
        ],
    },
    {
        "id": "2026-10-25-updates",
        "date": "2026-10-25",
        "category": "app",
        "title": {
            "ja": "Windows アプリの配布ページを置きました",
            "en": "A download page for my Windows apps",
        },
        "body": {
            "ja": [
                "自作の Windows アプリのインストーラーと、アプリ内の更新をここから配ります。"
                "DCS Mission Studio 以外は、配布元から受け取ったパスが要ります。",
            ],
            "en": [
                "Installers and in-app updates for my own Windows apps are now served from here. "
                "Every product except DCS Mission Studio needs a pass from the distributor. The page is in Japanese.",
            ],
        },
        "links": [
            {"href": "/updates/", "ja": "ダウンロード", "en": "Downloads"},
        ],
    },
    {
        "id": "2026-10-23-skyrunner",
        "date": "2026-10-23",
        "category": "app",
        "title": {
            "ja": "ブラウザで遊べるフライトゲーム Sunset Skyrunner を公開しました",
            "en": "Sunset Skyrunner, a flight game in your browser",
        },
        "body": {
            "ja": [
                "6 自由度の飛行力学で飛ぶブラウザ・フライトゲームです。"
                "リングを順にくぐるタイムアタック、パイロンを回るエアレース、着陸の 3 つのモードがあり、キーボードでもタッチでも操作できます。",
                "翌日にコックピット視点を足し、10 月 30 日には自機を F-15 型の機体に入れ替えました。",
            ],
            "en": [
                "A browser flight game built on a six-degree-of-freedom flight model, "
                "with three modes: a ring-threading time attack, a pylon air race and landing. "
                "Play with a keyboard or touch.",
                "A cockpit view arrived the next day, and on October 30 the player aircraft became an F-15-style jet.",
            ],
        },
        "links": [
            {"href": "/skyrunner", "ja": "Sunset Skyrunner", "en": "Sunset Skyrunner"},
        ],
    },
    {
        "id": "2026-10-23-dcs-skin-viewer",
        "date": "2026-10-23",
        "category": "app",
        "title": {
            "ja": "リバリー制作用のアプリ DCS Skin Viewer を公開しました (試用版)",
            "en": "DCS Skin Viewer for livery painters (trial)",
        },
        "body": {
            "ja": [
                "リバリーの画像を保存すると、変わった所を 3D の機体と UV 画像の両方に示す Windows アプリです。"
                "DCS のモデルとリバリーは読み取り専用で使います。",
            ],
            "en": [
                "A Windows app that highlights what changed on both the 3D aircraft and the UV image each time you save a livery. "
                "It reads your DCS models and liveries without changing them. Japanese UI.",
            ],
        },
        "links": [
            {"href": "/dcs-skin-viewer/", "href_en": "/dcs-skin-viewer/en/", "ja": "DCS Skin Viewer", "en": "DCS Skin Viewer"},
        ],
    },
    {
        "id": "2026-10-23-dcs-mission-studio",
        "date": "2026-10-23",
        "category": "app",
        "title": {
            "ja": "ミッションエディター DCS Mission Studio を公開しました (アルファ版)",
            "en": "DCS Mission Studio, a mission editor (alpha)",
        },
        "body": {
            "ja": [
                ".miz のグループ・天候・トリガーなどを編集し、原本を残して別名で保存する Windows アプリです。"
                "アルファ版なので、編集したミッションは DCS の Mission Editor で確認してから使ってください。",
            ],
            "en": [
                "A Windows app that edits groups, weather, triggers and more in a .miz and saves the result under a new name, leaving the original untouched. "
                "It is an alpha, so check edited missions in the DCS Mission Editor before use. Japanese UI.",
            ],
        },
        "links": [
            {"href": "/dcs-mission-studio/", "href_en": "/dcs-mission-studio/en/", "ja": "DCS Mission Studio", "en": "DCS Mission Studio"},
        ],
    },
    {
        "id": "2026-10-15-komagire",
        "date": "2026-10-15",
        "category": "app",
        "title": {
            "ja": "長い PDF を小分けに印刷する「こま切れ印刷」を公開しました",
            "en": "KOMAGIRE prints long PDFs in small batches",
        },
        "body": {
            "ja": [
                "長い PDF を小さなジョブに分け、1 部ずつ順に印刷する Windows アプリです。DCS とは関係のない個人プロジェクトです。",
            ],
            "en": [
                "A Windows app that prints long PDFs as small sequential jobs, one copy at a time. A personal project unrelated to DCS. Japanese UI.",
            ],
        },
        "links": [
            {"href": "/komagire/", "href_en": "/komagire/en/", "ja": "こま切れ印刷", "en": "KOMAGIRE"},
        ],
    },
    {
        "id": "2026-10-14-gatchan",
        "date": "2026-10-14",
        "category": "app",
        "title": {
            "ja": "大判ポスターを分割印刷する GATCHAN を公開しました",
            "en": "GATCHAN splits large posters for printing",
        },
        "body": {
            "ja": [
                "A0・A1 などの大判デザインを A4・A3 に分割し、貼り合わせ用の PDF を作ります。"
                "ブラウザの中だけで処理します。DCS とは関係のない個人プロジェクトです。",
            ],
            "en": [
                "Split A0/A1 designs across A4/A3 sheets into a tiled PDF for joining. "
                "Everything runs in your browser. A personal project unrelated to DCS.",
            ],
        },
        "links": [
            {"href": "/gatchan/", "ja": "GATCHAN", "en": "GATCHAN"},
        ],
    },
    {
        "id": "2026-09-27-privacy",
        "date": "2026-09-27",
        "category": "site",
        "title": {
            "ja": "プライバシーポリシーを置きました",
            "en": "Privacy policy published",
        },
        "body": {
            "ja": [
                "サイトの使われ方を知るために Google アナリティクスを使い始め、あわせてプライバシーポリシーを置きました。"
                "集める情報と cookie について書いています。",
            ],
            "en": [
                "We started using Google Analytics to understand how the site is used, and published a privacy policy "
                "describing what is collected and which cookies are set.",
            ],
        },
        "links": [
            {"href": "/privacy", "ja": "プライバシーポリシー", "en": "Privacy policy"},
        ],
    },
    {
        "id": "2026-09-27-drivecal",
        "date": "2026-09-27",
        "category": "app",
        "title": {
            "ja": "運転を振り返る DriveCal を公開しました",
            "en": "DriveCal for reviewing your drives",
        },
        "body": {
            "ja": [
                "スマホで記録した GNSS と加速度から、運転を地図・グラフ・3D で振り返るツールです。"
                "データは端末の中だけで処理します。DCS とは関係のない個人プロジェクトです。",
            ],
            "en": [
                "Review drives recorded on a phone (GNSS plus IMU) as a map, charts and 3D. "
                "Data is processed on your device only. A personal project unrelated to DCS.",
            ],
        },
        "links": [
            {"href": "/drivecal/", "ja": "DriveCal", "en": "DriveCal"},
        ],
    },
    {
        "id": "2026-09-10-english",
        "date": "2026-09-10",
        "category": "site",
        "title": {
            "ja": "サイトを英語でも読めるようにしました",
            "en": "The site is now available in English",
        },
        "body": {
            "ja": [
                "すべてのページを日本語と英語で表示できます。最初はブラウザの言語設定に合わせ、右上の JA / EN で切り替えられます。",
            ],
            "en": [
                "Every page is now available in Japanese and English. "
                "The site follows your browser's language at first, and you can switch with JA / EN at the top right.",
            ],
        },
    },
    {
        "id": "2026-09-10-fastbriefing",
        "date": "2026-09-10",
        "category": "tool",
        "title": {
            "ja": "ブリーフィング資料を作る FastBriefing を公開しました",
            "en": "FastBriefing turns a .miz into a briefing sheet",
        },
        "body": {
            "ja": [
                ".miz をブラウザに落とすと、フライト・経路・天候・通信・脅威・地図を 1 つのブリーフィング資料にまとめます。"
                "ファイルはサーバーに送らず、ブラウザの中だけで処理します。",
            ],
            "en": [
                "Drop a .miz into your browser to get one briefing sheet with flights, routes, weather, comms, threats and a map. "
                "The file never leaves your browser.",
            ],
        },
        "links": [
            {"href": "/briefing/", "ja": "FastBriefing", "en": "FastBriefing"},
        ],
    },
    {
        "id": "2026-09-04-site-redesign",
        "date": "2026-09-04",
        "category": "site",
        "title": {
            "ja": "サイトの見た目を落ち着いた色に変えました",
            "en": "A calmer look for the site",
        },
        "body": {
            "ja": [
                "サイト全体の配色を落ち着いた色に変えました。"
                "スマホでページの移動の欄が画面からはみ出していたのを直し、上に Discord への案内を置きました。",
            ],
            "en": [
                "The whole site moved to a calmer color scheme. "
                "We fixed the navigation running off the screen on phones and added a Discord invitation bar at the top.",
            ],
        },
    },
    {
        "id": "2026-08-24-landing-teacher",
        "date": "2026-08-24",
        "category": "tool",
        "title": {
            "ja": "着陸を採点する Landing Teacher を公開しました",
            "en": "Landing Teacher grades your landings",
        },
        "body": {
            "ja": [
                "着陸と着艦を自動で採点し (空母は LSO 式、陸上は A〜E)、進入の軌跡も見返せるツールです。公開したときの対象は Server 1 でした。",
            ],
            "en": [
                "A tool that grades landings and carrier traps automatically (LSO scale at sea, A–E ashore) and lets you replay your approach path. "
                "At launch it covered Server 1.",
            ],
        },
        "links": [
            {"href": "/landing-teacher/", "ja": "Landing Teacher", "en": "Landing Teacher"},
        ],
    },
    {
        "id": "2026-08-22-web-gca",
        "date": "2026-08-22",
        "category": "tool",
        "title": {
            "ja": "管制コンソール Web GCA を公開しました",
            "en": "Web GCA, an ATC console in your browser",
        },
        "body": {
            "ja": [
                "進入中の機体を拾い、GCA (PAR) のスコープとトークダウンを自動で作る管制卓です。GCI・TWR も同じ画面で扱えます。",
            ],
            "en": [
                "An ATC console that tracks inbound traffic and generates GCA (PAR) scopes and talkdown. GCI and TWR work on the same screen.",
            ],
        },
        "links": [
            {"href": "/gca/", "ja": "Web GCA", "en": "Web GCA"},
        ],
    },
    {
        "id": "2026-08-21-mygravitymap",
        "date": "2026-08-21",
        "category": "app",
        "title": {
            "ja": "MyGravityMap を公開しました",
            "en": "MyGravityMap is live",
        },
        "body": {
            "ja": [
                "Google マップのタイムライン履歴から、よく引き寄せられた場所を可視化します。"
                "データは端末の中だけで処理します。DCS とは関係のない個人プロジェクトです。",
            ],
            "en": [
                "Visualises the places that kept pulling you back, from your Google Maps timeline. "
                "Processed on your device only. A personal project unrelated to DCS.",
            ],
        },
        "links": [
            {"href": "https://gravitymap.freedomflight.jp/", "ja": "MyGravityMap", "en": "MyGravityMap"},
        ],
    },
    {
        "id": "2026-08-06-status-spectators",
        "date": "2026-08-06",
        "category": "site",
        "title": {
            "ja": "Status に、まだ機体に乗っていない人も出すようにしました",
            "en": "Status starts listing players who haven't picked a slot yet",
        },
        "body": {
            "ja": [
                "これまで Status のプレイヤー一覧は、ブリーフィング中や観戦中の人を数えていませんでした。"
                "機体に乗っている人を先に、観戦中の人を後ろに並べるようにし、Home の接続人数にも数えるようにしました。"
                "陣営の色が付いていなかったのもあわせて直しました。",
            ],
            "en": [
                "The Status player list used to leave out anyone still in the briefing or spectating. "
                "It was changed to show people in aircraft first and spectators after them, and Home started counting them as online too. "
                "Coalition colors, which were not being applied, are fixed as well.",
            ],
        },
        "links": [
            {"href": "/status", "ja": "Status", "en": "Status"},
        ],
    },
    {
        "id": "2026-06-23-guide-known-issues",
        "date": "2026-06-23",
        "category": "site",
        "title": {
            "ja": "プレイヤーガイドと Known Issues のページを置きました",
            "en": "Player guide and Known Issues pages",
        },
        "body": {
            "ja": [
                "FFS での遊び方をまとめたプレイヤーガイドと、サーバーの運用で見つけた問題と直し方を記録する Known Issues のページを置きました。",
            ],
            "en": [
                "We added a player guide on how to play on FFS, and a Known Issues page that records problems found while running the servers and how they were fixed.",
            ],
        },
        "links": [
            {"href": "/guide", "ja": "プレイヤーガイド", "en": "Player guide"},
            {"href": "/known-issues", "ja": "Known Issues", "en": "Known Issues"},
        ],
    },
    # ── サーバー・不具合・コミュニティ (サーバーの運用記録から) ──
    {
        "id": "2026-12-09-dcsserverbot-3-0-5-6",
        "date": "2026-12-09",
        "category": "server",
        "title": {
            "ja": "Discord の Bot (DCSServerBot) を 3.0.5.6 に更新しました",
            "en": "Discord Bot (DCSServerBot) updated to 3.0.5.6",
        },
        "body": {
            "ja": ["サーバーを動かしている DCSServerBot を 3.0.4.26 から 3.0.5.6 に更新しました。更新のため、Server 1 が 2 分ほど止まりました。"],
            "en": ["DCSServerBot, which runs the servers, went from 3.0.4.26 to 3.0.5.6. Server 1 was down for about two minutes during the update."],
        },
    },
    {
        "id": "2026-11-29-dcs-2-9-32",
        "date": "2026-11-29",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.32.30490 に更新しました",
            "en": "DCS updated to 2.9.32.30490",
        },
        "body": {
            "ja": [
                "全サーバーの DCS を 2.9.32.30490 に更新しました。Kola と Germany Cold War の地形が大きく作り直された版で、"
                "11 月 28 日の 23 時 39 分から 29 日の 0 時すぎまで、20 分あまり止まりました。",
            ],
            "en": [
                "All servers were updated to DCS 2.9.32.30490. This version reworked much of the Kola and Germany Cold War terrain, "
                "so the servers were down for a little over 20 minutes, from 23:39 on November 28 until just after midnight (JST).",
            ],
        },
    },
    {
        "id": "2026-11-24-bot-hang",
        "date": "2026-11-24",
        "category": "fix",
        "title": {
            "ja": "11 月 23 日から 24 日にかけて、Discord の Bot が応答しませんでした",
            "en": "The Discord Bot was unresponsive on November 23–24",
        },
        "body": {
            "ja": [
                "11 月 23 日の未明から 24 日の夜まで、Discord の Bot が応答しない状態でした。"
                "Server 2 が起動直後に落ちたときの記録から負荷のグラフを描こうとして、Bot が動けなくなっていました。"
                "この間は Server 1 の定期再起動も行われず、23 日の飛行の記録と録画は残っていません。",
                "24 日の夜に、同じことが起きないよう直して Bot を起動し直しました。",
            ],
            "en": [
                "From early on November 23 until the night of the 24th (JST), the Discord Bot did not respond. "
                "It got stuck trying to draw a load graph from the record of a moment when Server 2 crashed right after starting. "
                "Server 1's scheduled restart did not run either, and there are no flight records or recordings from the 23rd.",
                "On the night of the 24th we fixed the cause so it can't happen again and restarted the Bot.",
            ],
        },
    },
    {
        "id": "2026-11-08-coop-start-delay",
        "date": "2026-11-08",
        "category": "fix",
        "title": {
            "ja": "Server 2・3 の起動に 5 分ほどかかっていたのを直しました",
            "en": "Fixed: Servers 2 and 3 took about five minutes to start",
        },
        "body": {
            "ja": [
                "11 月 7 日の COOP の夜、Server 2・3 は起動を指示してから入れるまで 5 分ほどかかっていました。"
                "DCS を動かしている Wine が、起動のときの初期化で止まって待っていたためです。8 日の 0 時すぎに直しました。",
            ],
            "en": [
                "On the COOP night of November 7, Servers 2 and 3 took about five minutes from the start command until you could join. "
                "Wine, which runs DCS, was stalling during its startup initialisation. This was fixed just after midnight on the 8th (JST).",
            ],
        },
    },
    {
        "id": "2026-11-05-startup-hang",
        "date": "2026-11-05",
        "category": "fix",
        "title": {
            "ja": "DCS が起動の途中で止まり、起動し直しになる件を直しました",
            "en": "Fixed: DCS stalling partway through startup and being restarted",
        },
        "body": {
            "ja": [
                "DCS が起動の途中で止まり、6 分半ほどして強制的に起動し直しになることがありました。"
                "少なくとも 10 月 28 日から起きていて、定期再起動のあと入れるようになるまで十数分かかることがありました。"
                "10 月 28 日の COOP で Server 3 が起動できず Server 2 で開いたのも、同じ原因とみています。",
                "Bot と DCS の画面を受け持つ部分が、共有メモリを別々に見ていたのが原因で、11 月 5 日に直しました。",
            ],
            "en": [
                "DCS sometimes stalled partway through startup and was force-restarted about six and a half minutes later. "
                "It happened from at least October 28, and after a scheduled restart it could take over ten minutes before you could join. "
                "We believe it is also why Server 3 failed to start for the October 28 COOP, which then ran on Server 2.",
                "The cause was that the Bot and the part that provides DCS's display were looking at separate shared memory. It was fixed on November 5.",
            ],
        },
        "links": [
            {"href": "/known-issues#ipc-shm-startup-hang", "ja": "原因と直し方の記録 (Known Issues)", "en": "What went wrong and how it was fixed (Known Issues)"},
        ],
    },
    {
        "id": "2026-10-29-dcs-2-9-31",
        "date": "2026-10-29",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.31.29434 に更新しました",
            "en": "DCS updated to 2.9.31.29434",
        },
        "body": {
            "ja": ["全サーバーの DCS を 2.9.31.29434 に更新しました。"],
            "en": ["All servers were updated to DCS 2.9.31.29434."],
        },
    },
    {
        "id": "2026-10-07-dcs-2-9-30-28738",
        "date": "2026-10-07",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.30.28738 に更新しました",
            "en": "DCS updated to 2.9.30.28738",
        },
        "body": {
            "ja": ["全サーバーの DCS を 2.9.30.28738 に更新しました。"],
            "en": ["All servers were updated to DCS 2.9.30.28738."],
        },
    },
    {
        "id": "2026-10-01-dcs-2-9-30",
        "date": "2026-10-01",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.30.28536 に更新しました (直後の FPS の低下も同日に解消)",
            "en": "DCS updated to 2.9.30.28536 (and the FPS drop right after it, fixed the same day)",
        },
        "body": {
            "ja": [
                "全サーバーの DCS を 2.9.30.28536 に更新し、18 時 37 分に再開しました。",
                "更新の直後から、Server 1 の FPS が 117 前後から 77 に下がって戻らなくなりました。"
                "Linux のカーネルが特定の命令に罰則の待ち時間を入れていたためで、その設定を外して 21 時 23 分に戻しました。",
            ],
            "en": [
                "All servers were updated to DCS 2.9.30.28536 and came back at 18:37 (JST).",
                "Right after the update, Server 1's FPS dropped from about 117 to 77 and stayed there. "
                "The Linux kernel was inserting a penalty delay for a particular kind of instruction; we turned that setting off and FPS recovered at 21:23.",
            ],
        },
        "links": [
            {"href": "/known-issues#split-lock-misery", "ja": "原因と直し方の記録 (Known Issues)", "en": "What went wrong and how it was fixed (Known Issues)"},
        ],
    },
    {
        "id": "2026-09-29-server1-down",
        "date": "2026-09-29",
        "category": "fix",
        "title": {
            "ja": "9 月 29 日の夜、Server 1 に 1 時間半ほど入れませんでした",
            "en": "Server 1 was unavailable for about 90 minutes on the night of September 29",
        },
        "body": {
            "ja": [
                "20 時 53 分に Server 1 の DCS が落ち、そのあと起動できなくなりました。"
                "落ちたときに残ったプロセスがゲームのポートを使ったままになっていたためで、22 時台に Bot ごと起動し直して戻しました。",
            ],
            "en": [
                "Server 1's DCS crashed at 20:53 (JST) and then could not start again, "
                "because a process left over from the crash was still holding the game port. "
                "We restarted it together with the Bot and it was back around 22:00.",
            ],
        },
    },
    {
        "id": "2026-09-23-lag-regression",
        "date": "2026-09-23",
        "category": "fix",
        "title": {
            "ja": "Server 1・2 が時間とともに重くなっていたのを直しました",
            "en": "Fixed: Servers 1 and 2 getting slower over time",
        },
        "body": {
            "ja": [
                "9 月 22 日の朝から 23 日の 0 時まで、Server 1・2 が時間とともに重くなり、無人でも FPS が 30 を切っていました。"
                "22 日に Bot を作り直したとき、9 月 4 日の修正が抜けていたためで、23 日の 0 時すぎに入れ直しました。",
                "あわせて、Discord の負荷のグラフ (/serverload など) を日本時間で表示するようにしました。",
            ],
            "en": [
                "From the morning of September 22 until midnight on the 23rd (JST), Servers 1 and 2 grew slower over time, dropping below 30 FPS even with nobody on. "
                "The September 4 fix had gone missing when the Bot was rebuilt on the 22nd; it was put back just after midnight on the 23rd.",
                "Discord's load graphs (/serverload and the like) were switched to Japan time as well.",
            ],
        },
        "links": [
            {"href": "/news#2026-09-04-olympus-fps-fix", "ja": "9 月 4 日の修正", "en": "The September 4 fix"},
        ],
    },
    {
        "id": "2026-09-04-olympus-fps-fix",
        "date": "2026-09-04",
        "category": "fix",
        "title": {
            "ja": "Olympus を入れてから、無人でも FPS が下がっていく件を直しました",
            "en": "Fixed: FPS sinking even with nobody on after Olympus was added",
        },
        "body": {
            "ja": [
                "Olympus を入れてから、誰もいなくても 2 時間半ほどで FPS が 28 まで落ちるようになっていました。"
                "DCS を動かしている Wine のメモリの管理に問題があり、直した部品に差し替えました。直したあと、無人で 117 前後に戻りました。",
            ],
            "en": [
                "After Olympus was installed, FPS fell to 28 within about two and a half hours even with nobody on. "
                "The problem was in how Wine, which runs DCS, manages memory; we swapped in a fixed component. Afterwards, FPS was back to around 117 with nobody on.",
            ],
        },
        "links": [
            {"href": "/known-issues#wine-heap-lfh-olympus", "ja": "原因と直し方の記録 (Known Issues)", "en": "What went wrong and how it was fixed (Known Issues)"},
        ],
    },
    {
        "id": "2026-09-03-olympus",
        "date": "2026-09-03",
        "category": "server",
        "title": {
            "ja": "DCS Olympus を Server 1〜3 に入れました",
            "en": "DCS Olympus on Servers 1–3",
        },
        "body": {
            "ja": [
                "ブラウザから戦況を見たり、ユニットを配置・操作したりできる DCS Olympus (v2.0.5) を Server 1〜3 に入れました。"
                "URL はサーバーごとに別です。入れる作業をしていた昼から夕方にかけて、サーバーが何度か落ちました。",
            ],
            "en": [
                "DCS Olympus (v2.0.5), which lets you watch the battle and place and command units from a browser, was installed on Servers 1–3. "
                "Each server has its own URL. The servers went down several times during the installation, from midday into the evening.",
            ],
        },
        "links": [
            {"href": "/guide#olympus", "ja": "使い方 (プレイヤーガイド)", "en": "How to use it (player guide)"},
        ],
    },
    {
        "id": "2026-09-03-ecore-fix",
        "date": "2026-09-03",
        "category": "fix",
        "title": {
            "ja": "日によってサーバーの FPS が大きく落ちる件を直しました",
            "en": "Fixed: server FPS dropping sharply on some days",
        },
        "body": {
            "ja": [
                "同じ人数でも、日によってサーバーの FPS が 5〜30 まで落ちることがありました。"
                "Bot が DCS を CPU の省電力側のコア (E コア) に固定していたのが原因で、性能側のコア (P コア) に固定し直しました。",
                "調べるあいだ、8 月 20 日から Server 1 で SAM のレーダーを制御するスクリプトを外していましたが、かえって重くなったので元に戻しました。",
            ],
            "en": [
                "With the same number of players, server FPS sometimes fell to 5–30 depending on the day. "
                "The Bot had been pinning DCS to the CPU's efficiency cores (E-cores); we pinned it to the performance cores (P-cores) instead.",
                "While investigating, we ran Server 1 without the SAM radar-control script from August 20, but that made things worse, so we put it back.",
            ],
        },
        "links": [
            {"href": "/known-issues#ecore-affinity-lag", "ja": "原因と直し方の記録 (Known Issues)", "en": "What went wrong and how it was fixed (Known Issues)"},
        ],
    },
    {
        "id": "2026-09-03-dcs-2-9-29-27468",
        "date": "2026-09-03",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.29.27468 に更新しました",
            "en": "DCS updated to 2.9.29.27468",
        },
        "body": {
            "ja": ["全サーバーの DCS を 2.9.29.27468 に更新しました。"],
            "en": ["All servers were updated to DCS 2.9.29.27468."],
        },
    },
    {
        "id": "2026-08-27-dcs-2-9-29",
        "date": "2026-08-27",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.29.27278 に更新しました",
            "en": "DCS updated to 2.9.29.27278",
        },
        "body": {
            "ja": ["全サーバーの DCS を 2.9.29.27278 に更新しました。"],
            "en": ["All servers were updated to DCS 2.9.29.27278."],
        },
    },
    {
        "id": "2026-08-24-quiet-bot",
        "date": "2026-08-24",
        "category": "community",
        "title": {
            "ja": "Discord の Bot の投稿で通知が鳴らないようにしました",
            "en": "Discord Bot posts no longer ping you",
        },
        "body": {
            "ja": [
                "Bot の投稿は、通知音を鳴らさずに届くようにしました (DM はこれまでどおり鳴ります)。",
                "あわせて、Server 1 のゲーム内のチャットが Discord に流れていなかったのを直しました。設定に、もう無いチャンネルが残っていたためです。",
            ],
            "en": [
                "Bot posts were changed to arrive without a notification sound (DMs still notify as before).",
                "We also fixed Server 1's in-game chat not reaching Discord; the settings still pointed at a channel that no longer existed.",
            ],
        },
    },
    {
        "id": "2026-08-06-lardoon-missing-pilots",
        "date": "2026-08-06",
        "category": "fix",
        "title": {
            "ja": "Lardoon で一部のパイロットが表示されなかったのを直しました",
            "en": "Fixed: some pilots missing from Lardoon",
        },
        "body": {
            "ja": [
                "Lardoon では、同じスロットに後から座った人が、先に座っていた人の記録を消していました。"
                "人の飛行の 4 件に 1 件ほどが見えなくなっていたので直し、4 月の録画までさかのぼって取り込み直しました。録画時間の表示が崩れていたのもあわせて直しています。",
            ],
            "en": [
                "In Lardoon, whoever sat in a slot later overwrote the pilot who had been in it before. "
                "About one in four human flights had disappeared; that is fixed, and recordings back to April were re-imported. "
                "The broken recording-length display is fixed too.",
            ],
        },
        "links": [
            {"href": "https://lardoon.freedomflight.jp/", "ja": "Lardoon", "en": "Lardoon"},
        ],
    },
    {
        "id": "2026-08-04-tacview-recording-gap",
        "date": "2026-08-04",
        "category": "fix",
        "title": {
            "ja": "7 月 24 日から止まっていた Tacview の自動録画を直しました",
            "en": "Fixed: Tacview auto-recording stopped from July 24",
        },
        "body": {
            "ja": [
                "7 月 24 日に録画用のしくみを作り直したとき、つなぐ先のポートが既定の値に戻ってしまい、Tacview の自動録画が止まっていました。"
                "8 月 4 日に直しました。この 11 日ほどの録画は Lardoon にありません。",
            ],
            "en": [
                "When the recording service was rebuilt on July 24, it went back to connecting to the default port, and Tacview auto-recording stopped. "
                "It was fixed on August 4. There are no Lardoon recordings for those 11 days or so.",
            ],
        },
    },
    {
        "id": "2026-07-29-restart-twice",
        "date": "2026-07-29",
        "category": "server",
        "title": {
            "ja": "Server 1 の定期再起動を 1 日 2 回にしました",
            "en": "Server 1 moves to two restarts a day",
        },
        "body": {
            "ja": ["Server 1 の定期再起動を、毎日 4 時と 16 時の 2 回にしました。"],
            "en": ["Server 1's scheduled restart was changed to twice a day, at 04:00 and 16:00 (JST)."],
        },
    },
    {
        "id": "2026-07-29-slow-startup",
        "date": "2026-07-29",
        "category": "fix",
        "title": {
            "ja": "再起動のあと戻るまで時間がかかっていたのを直しました",
            "en": "Fixed: servers slow to come back after a restart",
        },
        "body": {
            "ja": [
                "7 月 25 日から、再起動のたびに DCS の立ち上がりが 5 分ほど遅れ、Discord の状態表示が黄色のまま止まっていました。29 日に直しました。",
            ],
            "en": [
                "From July 25, every restart left DCS about five minutes late to come up, and the status display on Discord stayed stuck on yellow. Fixed on the 29th.",
            ],
        },
    },
    {
        "id": "2026-07-23-dcs-2-9-28",
        "date": "2026-07-23",
        "category": "server",
        "title": {
            "ja": "DCS を 2.9.28.26283 に更新しました",
            "en": "DCS updated to 2.9.28.26283",
        },
        "body": {
            "ja": ["全サーバーの DCS を 2.9.28.26283 に更新しました。"],
            "en": ["All servers were updated to DCS 2.9.28.26283."],
        },
    },
    {
        "id": "2026-06-16-dcs-2-9-27-crash",
        "date": "2026-06-16",
        "category": "fix",
        "title": {
            "ja": "DCS 2.9.27 に上げたあと、全サーバーが起動しなかった件を直しました",
            "en": "Fixed: no server would start after the DCS 2.9.27 update",
        },
        "body": {
            "ja": [
                "6 月 13 日に DCS を 2.9.27.24969 に上げたあと、全サーバーが起動の直後に落ちるようになり、16 日の朝まで入れませんでした。"
                "DCS を動かしている Wine を 11 に上げ、DCS が使う部品の一つを差し替えて直しました。",
            ],
            "en": [
                "After DCS was updated to 2.9.27.24969 on June 13, every server crashed right after starting, and nobody could join until the morning of the 16th. "
                "We upgraded Wine, which runs DCS, to version 11 and replaced one of the components DCS uses.",
            ],
        },
        "links": [
            {"href": "/known-issues#wine-stub-crash", "ja": "原因と直し方の記録 (Known Issues、英語)", "en": "What went wrong and how it was fixed (Known Issues)"},
        ],
    },
    {
        "id": "2026-04-20-restarts",
        "date": "2026-04-20",
        "category": "server",
        "title": {
            "ja": "Server 1 を毎日再起動し、落ちたサーバーは自動で起動し直すようにしました",
            "en": "Daily restarts for Server 1, and automatic recovery after crashes",
        },
        "body": {
            "ja": [
                "4 月 20 日から、Server 1 を毎日 4 時に再起動するようにしました。"
                "21 日からは、どのサーバーも落ちたら Bot が自動で起動し直すようにしました。",
            ],
            "en": [
                "From April 20, Server 1 was set to restart every day at 04:00 (JST). "
                "From the 21st, the Bot started bringing any server back automatically if it crashed.",
            ],
        },
    },
    {
        "id": "2026-04-19-open-alpha",
        "date": "2026-04-19",
        "category": "community",
        "title": {
            "ja": "Open α を始めました",
            "en": "Open alpha begins",
        },
        "body": {
            "ja": [
                "サーバー名を「FFS open alpha 1〜3」に変え、Open α として公開しました。"
                "当時の役割は、Server 1 が常に動かしておく枠、Server 2 が自由に使える枠、Server 3 が COOP やイベントの枠 (開いていないときは自由) でした。",
                "ミッションの入れ替えやサーバーの起動、Discord からのミッションのアップロードを、だれでも行えるようにしました。"
                "各サーバーの status チャンネルに負荷のグラフを常に出すようにし、プレイヤー向けのマニュアルも用意しました。",
            ],
            "en": [
                "The servers were renamed \"FFS open alpha 1–3\" and opened as the open alpha. "
                "At the time, Server 1 was the always-on server, Server 2 was free to use, and Server 3 was for COOP and events (free to use when nothing was on).",
                "Everyone could now change missions, start servers and upload missions from Discord. "
                "Each server's status channel got a live load graph, and a player manual was published.",
            ],
        },
    },
    {
        "id": "2026-04-19-comms-tacview",
        "date": "2026-04-19",
        "category": "server",
        "title": {
            "ja": "全サーバーで SRS・LotATC・Tacview が使えるようになりました",
            "en": "SRS, LotATC and Tacview on every server",
        },
        "body": {
            "ja": [
                "無線の SRS、管制 (GCI) の LotATC、Tacview のリアルタイムの配信を、すべてのサーバーで使えるようにしました。"
                "Tacview の自動録画も始め、ライブマップの Sneaker と、録画を探して見られる Lardoon をブラウザで公開しました。",
            ],
            "en": [
                "SRS radio, LotATC for GCI, and real-time Tacview streaming became available on every server. "
                "Tacview auto-recording started too, and Sneaker (a live map) and Lardoon (search and watch recordings) opened in the browser.",
            ],
        },
        "links": [
            {"href": "https://sneaker.freedomflight.jp/", "ja": "Sneaker", "en": "Sneaker"},
            {"href": "https://lardoon.freedomflight.jp/", "ja": "Lardoon", "en": "Lardoon"},
        ],
    },
    {
        "id": "2026-04-19-bot-stats",
        "date": "2026-04-19",
        "category": "community",
        "title": {
            "ja": "Discord で戦績や着艦の結果を見られるようにしました",
            "en": "Stats and carrier landing results on Discord",
        },
        "body": {
            "ja": [
                "Discord の Bot に、着艦や射爆の結果を流す FunkMan、PvP の TrueSkill ランキング、ログブック、グリーニーボード、"
                "サーバーに入ったときの案内などを足しました。",
            ],
            "en": [
                "The Discord Bot gained FunkMan (posts carrier landing and range results), a TrueSkill PvP ranking, logbooks, a greenie board, "
                "a welcome message when you join a server, and more.",
            ],
        },
    },
    {
        "id": "2026-04-18-servers-up",
        "date": "2026-04-18",
        "category": "server",
        "title": {
            "ja": "新しいサーバーで 3 台が動き始めました",
            "en": "Three servers up and running on the new setup",
        },
        "body": {
            "ja": [
                "新しいサーバー基盤で、DCS の専用サーバー 3 台 (当時の名前は FFS Closed Beta) が動き始めました。"
                "当時の DCS は 2.9.25.21402 で、SuperCarrier の空母も使えるようにしました。",
            ],
            "en": [
                "Three DCS dedicated servers (then called FFS Closed Beta) started running on the new setup. "
                "They ran DCS 2.9.25.21402, with SuperCarrier available.",
            ],
        },
    },
    {
        "id": "2026-04-19-site-open",
        "date": "2026-04-19",
        "category": "site",
        "title": {
            "ja": "freedomflight.jp を公開しました",
            "en": "freedomflight.jp is open",
        },
        "body": {
            "ja": [
                "FFS のサーバーの状況を見られるサイトです。"
                "各サーバーのミッション・天候・接続中のプレイヤーと、直近 1 時間の FPS などの推移、月間のリーダーボード、リプレイ (.trk) のダウンロードを載せました。"
                "ライブマップの Sneaker と、Tacview の録画を集めた Lardoon にもここから行けます。",
            ],
            "en": [
                "We opened a site for checking on the FFS servers: each server's mission, weather and players online, "
                "the last hour of FPS and other load figures, a monthly leaderboard, and replay (.trk) downloads. "
                "It also links to Sneaker, the live map, and Lardoon, the Tacview archive.",
            ],
        },
        "links": [
            {"href": "/status", "ja": "Status", "en": "Status"},
            {"href": "/leaderboard", "ja": "Leaderboard", "en": "Leaderboard"},
            {"href": "/tracks", "ja": "Replays", "en": "Replays"},
        ],
    },
]


def _text(value, lang: str):
    """{"ja": ..., "en": ...} から lang の値を取る。無ければ ja に落とす。"""
    if not isinstance(value, dict):
        return None
    return value.get(lang) or value.get("ja")


ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# リンクに使ってよい形。javascript: などは autoescape では防げないので、ここで落とす
_SAFE_HREF = ("/", "https://")


def _localize(item: dict, lang: str) -> dict | None:
    """表示用に 1 言語へ畳む。形が崩れていれば None (その記事は出さない)。"""
    try:
        day = date.fromisoformat(item["date"])
        title = _text(item["title"], lang)
        if not isinstance(item["id"], str) or not ID_RE.match(item["id"]) or not title:
            raise ValueError("id の形が違うか、title が空")
        body = _text(item.get("body"), lang) or []
        if isinstance(body, str):
            body = [body]
        links = []
        for link in item.get("links") or []:
            label = _text(link, lang)
            # 英語版が別の URL のページ (/komagire/en/ など) は href_en に書く
            href = (lang == "en" and link.get("href_en")) or link.get("href")
            if isinstance(href, str) and href.startswith(_SAFE_HREF) and not href.startswith("//") and label:
                links.append({
                    "href": href,
                    "label": label,
                    "external": href.startswith("https://"),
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


def remote_items(data) -> list[dict]:
    """Bot の GET /news/published の応答 ({"items": [...]}) を ITEMS と同じ形の dict の並びにする。

    Bot 側で検査済みだが、ここでも形の崩れた行は _localize が飛ばす。リンクは持たせない。
    並びは公開の新しい順 (published_at の降順) にそろえる。
    """
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    rows = []
    for it in items:
        if not isinstance(it, dict):
            continue
        rows.append({
            "id": it.get("id"),
            "date": it.get("date"),
            "category": it.get("category"),
            "title": it.get("title"),
            "body": it.get("body"),
            "published_at": it.get("published_at") or "",
        })
    rows.sort(key=lambda r: str(r["published_at"]), reverse=True)
    return rows


def entries(lang: str, limit: int | None = None, remote: list[dict] | None = None) -> list[dict]:
    """日付の新しい順。

    remote は Bot で公開されたお知らせ (remote_items の戻り値)。同じ id ならリポジトリの
    ITEMS を優先する。同じ日付どうしは、remote (公開の新しい順) → ITEMS の並びの順 (sort は安定)。
    """
    own_ids = {i.get("id") for i in ITEMS if isinstance(i, dict)}
    pending = [i for i in (remote or []) if isinstance(i, dict) and i.get("id") not in own_ids]
    rows = [r for r in (_localize(i, lang) for i in [*pending, *ITEMS]) if r]
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows[:limit] if limit is not None else rows


def by_month(lang: str, remote: list[dict] | None = None) -> list[dict]:
    """/news 用に月ごとにまとめる (新しい月から)。[{"id", "label", "rows"}, ...]"""
    groups: list[dict] = []
    for row in entries(lang, remote=remote):
        key = row["date"].strftime("%Y-%m")
        if not groups or groups[-1]["id"] != key:
            d = row["date"]
            label = f"{d.year} 年 {d.month} 月" if lang == "ja" else f"{_MONTHS_EN[d.month - 1]} {d.year}"
            groups.append({"id": key, "label": label, "rows": []})
        groups[-1]["rows"].append(row)
    return groups
