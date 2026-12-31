# FFS-LandingPage

FFS DCS コミュニティの **公開ランディング + ステータスサイト + リバースプロキシ**。

- Home / Status / Leaderboard / Replays の 4 ページ構成
- DCSServerBot (DCSSB) の RestAPI + Tracks API を参照してサーバ状況・戦績・リプレイ DL を提供
- postgres `serverstats` を読み取り専用で直接叩き、FPS/CPU/Memory の時系列グラフを SVG で描画
- Caddy を前段に立て、`freedomflight.jp` / `sneaker.~` / `lardoon.~` / `casttac.~` / `gravitymap.~` / `line.iyakusai.com` を Host ヘッダで振り分け
- `freedomflight.jp/gca/` は ../ffs-dcs-server の `dcs-web-gca` コンテナへパス振り分け (管制卓)
- Let's Encrypt で TLS 自動発行・自動更新
- Caddy で共通のセキュリティヘッダを付与 ([セキュリティ](#セキュリティ) 参照)

## スタック

- **FastAPI + Jinja2 + HTMX** (15 / 30 秒ポーリング)
- **Caddy v2** リバースプロキシ + TLS 終端 + 静的ホスト
- **psycopg 3** で postgres serverstats を async SELECT
- **in-memory cache** (`app/cache.py`) で F5 連打時の upstream 負荷を遮断
- **JA/EN 二言語** (`app/i18n.py`): `?lang=` → cookie (`ffs_lang`) → `Accept-Language` (ja も en も無ければ en) → ja の優先順で解決。UI 語句は辞書、長文はテンプレ内 `{% if lang == 'ja' %}` ブロック。HTMX polling も cookie で言語を引き継ぐ
- **Google Analytics 4** (任意): `.env` の `GA_MEASUREMENT_ID` を設定したときだけ `base.html` に gtag.js を出す。HTMX の `/panel/*` は base を継承しないので polling はページビューに数えない。GA 利用の開示は `/privacy`

## 公開 URL

| URL | 役割 |
|---|---|
| `https://freedomflight.jp/` | Home (intro + live stats + お知らせの最新 3 件) |
| `https://freedomflight.jp/news` | お知らせ — サイト・サーバーの更新や不具合の修正。下の「お知らせ (/news)」参照 |
| `https://freedomflight.jp/campaign` | PvPvE キャンペーン (FFS Campaign test) のいまの戦況と遊び方。上のメニューの Campaign、Home のサーバの行、ガイドの Campaign の行、お知らせから入る。下の「キャンペーンの戦況」参照 |
| `https://freedomflight.jp/status` | サーバ状況 + Server Load 時系列 |
| `https://freedomflight.jp/leaderboard` | 月次リーダーボード |
| `https://freedomflight.jp/rewards` | フライトボード — 部門別リワードの称号・順位 (総合 / 主催 / リード / COOP参加 / フリーフライト / ミッション制作)。Discord ログインで自分の状況も見られる。下の「フライトボードと Discord ログイン」参照 |
| `https://freedomflight.jp/tracks` | DCS リプレイ (.trk) 一覧 + ダウンロード |
| `https://freedomflight.jp/skyrunner` | Sunset Skyrunner — ブラウザ・フライトゲーム (6 自由度の飛行力学 + HUD、コックピット視点あり)。モードはリング・ラン / エアレース (パイロン) / 着陸。`app/static/skyrunner/` の静的 1 ページを FastAPI が返す (`world.js` が地形・島の飛行場・レースコース、`aircraft.js` が自機 (形状データは `f15model.js`)・`racer.js` がレース機の機体モデル、`cockpit.js` がコックピットの内装、`sound.js` が合成音)。飛行力学は `tests/skyrunner/flightmodel.test.js`、飛行場・コース・着陸は `tests/skyrunner/world.test.js` (どちらも `node` で実行) で検証 |
| `https://freedomflight.jp/gca/` | Web GCA 管制卓 — 実体は姉妹 repo [DCSWebGCA](https://github.com/MasterMk2/DCSWebGCA) のコンテナ (`ffs-dcs-web-gca:8080`)。サブドメインではなく `handle_path /gca/*` で出しているので DNS 追加不要。WebSocket も同経路 |
| `https://line.iyakusai.com/webhook` | 医薬祭 公式LINE の Webhook 受け口 (LAN 内の別ホストへ転送、他のパスは 404)。`iyakusai.com` 本体は別ホストで配信していて、この Caddy には届かない |
| `https://sneaker.freedomflight.jp/` | Sneaker (Live Map) — 実体は姉妹 repo コンテナ |
| `https://lardoon.freedomflight.jp/` | Lardoon (Tacview Replay archive) |
| `https://casttac.freedomflight.jp/` | CastTAC (Tacview の録画のアーカイブ、ブラウザ内ビューア、ライブ表示) — 実体は別プロジェクトのコンテナ (`casttac:3883`、dcs_network に参加) |
| `https://gravitymap.freedomflight.jp/` | MyGravityMap — DCS とは無関係の個人ツール (姉妹 repo)、完全静的、file_server 配信 |
| `https://freedomflight.jp/updates/<製品>/` | 自作デスクトップ製品のアプリ内更新とフルインストーラ。下の「更新配信」参照 |

## お知らせ (/news)

- **記事の置き場所**: 2 つある。
  - `app/news.py` の `ITEMS`。1 件は `id`・`date`・`category`・`title`・`body`・`links` (任意) で、`title` と `body` は ja / en の両方を書く。足すときは PR → マージ → 再ビルドで反映する。
  - DCS の更新は、Bot (姉妹 repo の `ffs_dcsupdate` プラグイン) が更新の成功時に下書きを作り、DCS Admin が Discord の管理チャンネルで［公開する］を押したものを `GET {DCSSB_NEWS_PREFIX}/published` で出す。サイトは 60 秒毎に読み (`app/main.py` の `news_cache`)、`ITEMS` と合わせて並べる。同じ id なら `ITEMS` が勝つ。Bot が落ちていても直近の成功値か `ITEMS` だけで表示を続ける。これからの DCS の更新は `ITEMS` に手で書かない (二重になる。`/ffs dcsupdate` を通らずに更新したときだけ手で書く)。
- **Claude の作業に同梱する決まり**: 利用者に見える FFS の変更 (サイト・ツール・サーバーの設定・不具合の修正・Known Issues の記事) を Claude が PR にするときは、同じ PR の `ITEMS` にお知らせを 1 件足し、反映前に文面を見てもらう。サーバー側だけの変更は、このリポジトリに別の小さな PR を作る。
- **並び**: 日付の新しい順で、`/news` では月ごとの見出しで区切る。同じ日付は、Bot で公開した記事 (公開の新しい順) → `ITEMS` の上にある記事の順なので、新しい記事は `ITEMS` の先頭に足す。Home にはサーバーの下に最新 3 件の見出しだけを出し、押すと `/news#<id>` のその記事へ飛ぶ。`id` は公開後に変えない (外から張られたリンクが切れる)。
- **書き方**: `date` は利用者に見えるようになった日 (JST)。本文は文字のまま出す (HTML は効かない)。リンクは `links` に書き、`/` か `https://` で始まるものだけを出す (ほかは捨てる)。`https://` は新しいタブで開く。英語版が別の URL のページは `href_en` に書く。区分は `CATEGORIES` (サーバー / ツール / 不具合 / コミュニティ / サイト / アプリ)。公開リポジトリなので、LAN のアドレス・ホスト名・メンバーの個人名は書かない。
- **書き間違い**: サイトは形の崩れた記事を飛ばしてログに残すだけで、落ちない。形の検査は `tests/test_news.py` が行うので、記事を足したら必ず `pytest tests/test_news.py` を流す。

## キャンペーンの戦況 (/campaign)

- **データ**: キャンペーンのサーバーが上書きし続ける `status.json` を 20 秒毎に読む (`app/campaign.py`、`app/main.py` の `campaign_cache`)。入っているのは、点・ラウンド・拠点の持ち主・出来事・過去のラウンドの結果だけ。部隊の位置や数、人の名前は入れない約束で、サイトも知らない項目は捨てる。約束の全文はキャンペーンのリポジトリにある。
- **置き場所**: `.env` の `FFS_CAMPAIGN_DIR` に、`status.json` を書く公開用のフォルダを指定する (読み取り専用で `/campaign` に入る)。隣のフォルダには部隊の位置などが入っているので、親フォルダは指定しない。コンテナの実行ユーザー (`APP_UID`) が読める権限にしておく。手元で動かすときは、環境変数 `CAMPAIGN_STATUS_FILE` でファイルを直接指定できる。
- **読めないとき**: 書きかけ・256 KB 超・形の違うファイルは使わず、直近に読めた値を出し続ける。一度も読めていなければ「まだ届いていない」と出す。拠点・出来事・過去のラウンドは 1 行ずつ確かめ、形の違う行だけを飛ばす。
- **表示**: `/campaign` の先頭と `/panel/campaign` (HTMX、30 秒毎) は同じ `campaign_panel.html`。ファイルの時刻が 3 分より古ければ、サーバーが止まっているか再起動中とみなし、最後の値を「○時○分の戦況」として残す。決着の後に次のラウンドの時刻 (`next`) が無いときは、サーバーが動いていれば「朝 7:00 の再起動から」と出す。Home では、名前が `campaign.SERVER_NAME` と同じサーバーの行に 1 行足す (サーバーの名前を変えたらここも直す)。
- **略図**: 拠点の置き場所は `campaign.MAP_LAYOUT` に id ごとに書いてある。拠点を足したときは、ここに足すまで一覧にだけ出る。
- **テスト**: `tests/test_campaign_status.py`。合成した `status.json` で、進行中・決着・古い・未着・書きかけなどを確かめる。

## フライトボードと Discord ログイン (/rewards)

- **公開ボード**: DCSSB の ffs_points プラグインの `GET {DCSSB_POINTS_PREFIX}/board` を 60 秒毎にバックグラウンドで取得する (`app/main.py` の `points_cache`)。点数は表示しない。順位・名前・称号だけを出し、名前は HTML エスケープする。上流が落ちていてもページは表示し、汎用の案内文を出す。
- **本人欄**: ログインしているときだけ `GET {DCSSB_POINTS_PREFIX}/member/{discord_id}` を都度呼ぶ。404 は「DCS と Discord の連携なし (.linkme)」、503 は「集計の準備中」として案内する。`opted_out` の人には公開停止の案内を出す。
- **Discord ログイン**: OAuth2 の Authorization Code、scope は `identify` のみ。`state` は署名付き cookie `ffs_oauth_state` (10 分) で照合する。アクセストークンは保存せず、Discord ユーザー ID だけを署名付き cookie `ffs_session` (7 日、HttpOnly・Secure・SameSite=Lax) に入れる。ログアウトは POST で、CSRF トークン付き。
- **署名**: 標準ライブラリの hmac (SHA-256) で行う。新規依存は入れていない。用途ごとに接頭辞を変えて、cookie の流用を防ぐ。
- **無効化**: `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` / `DISCORD_REDIRECT_URI` / `SESSION_SECRET` (32 文字以上) がどれか欠けると、ログインボタンを出さず `/auth/discord/*` は 404 になる。公開ボードは動く。
- **Discord Developer Portal**: Application を作る (Bot は不要)。OAuth2 → Redirects に `DISCORD_REDIRECT_URI` と同じ URL (例 `https://freedomflight.jp/auth/discord/callback`) を登録する。Client Secret は OAuth2 の画面で確認・再生成できる。
- **テスト**: `tests/test_points_board.py` (公開ボードの表示と上流障害)、`tests/test_discord_login.py` (OAuth の state 照合、本人欄、ログアウト、無効化)。Discord と DCSSB は `auth.TRANSPORT` / `dcssb.TRANSPORT` を MockTransport に差し替えて偽装し、実際の通信はしない。

## 本人用ヘルスダッシュボード (/health)

- **見える人**: データの持ち主本人 (`HEALTH_OWNER_DISCORD_ID`) が Discord でログインしているときだけ、`/health` の心拍パネルの下に出る。ほかの人には今までどおりで、`/panel/health-dashboard` は 404 を返す (その環境で有効にしているかどうかも知らせない)。ログインは `/rewards` のボタンから行う。
- **データ**: 姉妹 repo GoogleHealthCollector の認証付き API (`/api/summary`、`/api/points?type=sleep`、`/api/zones/daily`) を、サイト側が Bearer トークン付きで読む (`app/ghc.py`)。`/api/zones/daily` は後から足された口で、持たない版の GoogleHealthCollector (404) ではゾーンの図を出さないだけで、ほかは今までどおり動く。この口だけが失敗したときは、ほかの群を出したまま注記を出す。同じ期間は 120 秒だけメモリに持つ。GoogleHealthCollector の公開 API (`GHC_PUBLIC_TYPES`) は広げていないので、認証なしで取れるのは引き続き心拍だけ。
- **内容**: 活動 (歩数・距離・消費カロリーなど)、睡眠 (時間・ステージ内訳・就寝と起床)、心臓の指標 (安静時心拍・HRV・心拍ゾーン別の滞在時間など)、体の計測値 (SpO2・呼吸数・皮膚温・体重・体脂肪率)。期間は 7 / 30 / 90 日。組み立ては `app/health_dash.py`、図は `app/charts.py`。
- **表示の決めごと**: 歩数のように 1 日かけて積み上がる値は今日ぶんを「途中」と示し、平均・最小・最大から外す。期間内に記録が無い指標は値を出さず、最後の記録日だけを添える。心拍ゾーンの図に積むのは「中程度」以上だけで、安静時を含む「軽い」は表にだけ載せる (積むとほかが見えなくなる)。ゾーンの色は負荷の順の濃淡なので、今日ぶんが途中であることは色でなく、見出しの印・吹き出し・表の `*` で示す。
- **無効化**: `GHC_BASE_URL` / `GHC_AUTH_TOKEN` (32 文字以上) / `HEALTH_OWNER_DISCORD_ID` のどれかが欠けるか、Discord ログインが無効なら、枠ごと出ない。
- **トークンの届く範囲**: `GHC_AUTH_TOKEN` は GoogleHealthCollector の全データを読めるので、内部ネットワーク専用にしている。外向きの `/health/v2/` では、Caddy が `?token=` 付きの要求を 403 で返し、`Authorization` ヘッダを取り除く (`caddy/Caddyfile`)。外からの入口はパスワードのログインだけで、サイトは Caddy を通らず `GHC_BASE_URL` へ直接つなぐ。
- **テスト**: `tests/test_health_dashboard.py`。GoogleHealthCollector は `ghc.TRANSPORT` を MockTransport に差し替えて偽装し、値はすべて合成したものを使う。

## 更新配信 (/updates/)

EddiePDF / Transinglater / IshikawADE / GUNYUPDF / ALLOCR / DcsMissionStudio のアプリ内更新の取得元。Caddy の file_server で
`FFS_UPDATES_DIR` (git 管理外) を配るだけで、アプリは置かれた `update.json` の ML-DSA-87 署名
(2026 年までに配った版は、併記した Ed25519 署名) を、製品に埋め込んだ公開鍵で検証してから使う。サーバーには秘密鍵を置かない。

- `/updates/<製品>/update.json` (署名付き manifest)、`files/` (アプリが取る成果物)、`full/` (ブラウザ用のフルインストーラ)
- `dcs-mission-studio` は公開。それ以外は basic_auth の「パス」が要る (ID `<製品>-<名前>` はその製品だけ、
  `dev-<名前>` は全製品)。パスの一覧は `FFS_UPDATE_PASSES_DIR` の `*.users` (git 管理外)。1 つも無ければ全部 401
- 設定は `caddy/Caddyfile` の `(update_distribution)`。手元の試験: `scripts/test-update-distribution.sh` (docker が要る)
- 署名・パスの発行・配置の手順は、署名の道具 (別管理、手元専用) の RUNBOOK にある

## トポロジ

```
 [WAN] :80/:443
   │
   ▼
 [Router NAPT]  →  <HOST_LAN_IP>:CADDY_HTTP_PORT / CADDY_HTTPS_PORT
                    │
                    ▼
                 [ ffs-caddy ]  :80 / :443 (TLS 終端、Host 振り分け)
                    ├─── freedomflight.jp   → reverse_proxy ffs-website:8000
                    ├─── sneaker.~          → reverse_proxy ffs-sneaklardooon:7788
                    ├─── lardoon.~          → reverse_proxy ffs-sneaklardooon:3883
                    ├─── casttac.~          → reverse_proxy casttac:3883
                    ├─── gravitymap.~       → file_server ./gravitymap/
                    └─── line.iyakusai.com  → /webhook のみ LAN 内の別ホストへ

 [ ffs-website ] (本 repo FastAPI 本体)
   │
   ├─ dcs_network ── DCSSB WebService (dcs-server-1:9876)
   │                   ├─ /stats/* (RestAPI plugin)
   │                   └─ /tracks/* (Tracks endpoint)
   └─ db_network  ── postgres (ffs-postgres:5432, role=ffs_landing_ro)
                        └─ SELECT from serverstats
```

ホスト側のポート番号 (`CADDY_HTTP_PORT` / `CADDY_HTTPS_PORT`) や LAN 内の転送先など、
内部ネットワークの構成は `.env` で与え、リポジトリには書かない (`.env.example` 参照)。

## 構成

```
FFS-LandingPage/
├── docker-compose.yml     # ffs-website + caddy、external 参加 (dcs_network, db_network)
├── Dockerfile             # python:3.12-slim + uvicorn(--forwarded-allow-ips=*)、非 root で実行
├── requirements.txt       # fastapi / uvicorn / jinja2 / httpx / psycopg[binary]
├── .env.example
├── caddy/
│   └── Caddyfile          # freedomflight / sneaker / lardoon / casttac / gravitymap / line.iyakusai サイトブロック + 共通セキュリティヘッダ
├── iyakusai/              # 医学薬学祭サイトの静的 HTML の原本 (配信は別ホスト。この Caddy では配信しない)
└── app/
    ├── main.py            # FastAPI ルート / lifespan で cache 起動 / render() が lang と t() を注入
    ├── cache.py           # Fetcher[T] (周期リフレッシュ async キャッシュ)
    ├── dcssb.py           # DCSSB RestAPI + Tracks クライアント
    ├── db.py              # postgres serverstats RO クライアント + スパークライン生成
    ├── campaign.py        # キャンペーンの戦況 (status.json の読み取り・検査・表示の組み立て)
    ├── i18n.py            # JA/EN 辞書 + 言語解決 (?lang= / cookie / Accept-Language)
    ├── templates/         # Jinja2 (base + home + index + leaderboard + tracks + panels)
    └── static/style.css
```

## セットアップ

### 前提
- 姉妹リポジトリ [`ffs-dcs-server-ops`](https://github.com/KeN7879/ffs-dcs-server-ops) が同一ホストで稼働中
- DCSSB RestAPI plugin と Tracks endpoint が有効化済
- postgres に read-only role (`ffs_landing_ro`) 作成済、`serverstats` に SELECT 付与済

### 初回

1. **`.env` を用意** (姉妹 repo と同値 + DB DSN):
   ```bash
   cp .env.example .env
   # DCSSB_API_KEY=<姉妹 repo と同じ値>
   # DCSSB_DB_URL=postgresql://ffs_landing_ro:<pass>@ffs-postgres:5432/dcsserverbot
   # 必須 (未設定なら compose が起動前に止まる):
   #   CADDY_HTTP_PORT / CADDY_HTTPS_PORT            ルータが転送してくるホスト側ポート
   #   HERMES_LINE_WEBHOOK_UPSTREAM / HERMES_GCAL_WEBHOOK_UPSTREAM /
   #   IYAKUSAI_LINE_WEBHOOK_UPSTREAM                LAN 内の転送先 (host:port)
   ```

2. **`./data` の所有者を合わせる** (初回のみ)。ffs-website は非 root
   (`APP_UID:APP_GID`、既定 `10001:10001`) で動き、書けるのは `./data` だけ:
   ```bash
   mkdir -p data && sudo chown -R 10001:10001 data   # APP_UID/APP_GID を変えたらその値
   ```

3. **起動**:
   ```bash
   docker compose up -d --build
   ```

4. **ルータ NAPT** で `WAN:80 → <HOST_LAN_IP>:<CADDY_HTTP_PORT>`, `WAN:443 → <HOST_LAN_IP>:<CADDY_HTTPS_PORT>` を設定

5. **ファイアウォール** (UFW 等で既定 deny の場合): ホストで `CADDY_HTTP_PORT` / `CADDY_HTTPS_PORT` (tcp) の受信を許可

6. **DNS** を各 FQDN で設定:
   - `freedomflight.jp`
   - `sneaker.freedomflight.jp`
   - `lardoon.freedomflight.jp`
   - `casttac.freedomflight.jp`
   - `gravitymap.freedomflight.jp`
   - `line.iyakusai.com`

7. ブラウザで `https://freedomflight.jp/` にアクセス。初回のみ Caddy が LE 発行で
   数秒 delay、以降は 60 日前後の自動更新に乗る。

### 更新

```bash
git pull
docker compose up -d --build
```

#### 既存環境への初回反映 (非 root 化・内部アドレスの `.env` 化を取り込むとき、一度だけ)

`.env` の追記と `./data` の所有者変更をしないと、`docker compose up` が必須変数の
エラーで止まる、または Fitbit トークンを保存できない。

1. `git pull` の前に、今の `docker-compose.yml` の caddy の `ports` (ホスト側ポート) と
   `caddy/Caddyfile` の LAN 内宛て `reverse_proxy` 先 (3 か所) を控える
2. `git pull` し、`.env` に `CADDY_HTTP_PORT` / `CADDY_HTTPS_PORT` と
   `HERMES_LINE_WEBHOOK_UPSTREAM` / `HERMES_GCAL_WEBHOOK_UPSTREAM` /
   `IYAKUSAI_LINE_WEBHOOK_UPSTREAM` を 1. の値で追記する
3. `docker compose config --quiet` がエラーなく終わることを確認する
4. ホスト上に uid 10001 で動くプロセスやコンテナが無いことを確認する
   (`ps -eo uid,cmd | awk '$1==10001'`。あれば `APP_UID` / `APP_GID` を別の値にする。
   同じ uid だと、ffs-website から `/host/proc` 経由でそのプロセスの環境変数などが読める)。
   続けて `mkdir -p data && sudo chown -R 10001:10001 data` (`APP_UID` / `APP_GID` を変えたらその値)
5. `docker compose up -d --build` (caddy も作り直されるので、全サイトが数秒止まる)
6. 3 つの Webhook の経路が 503 / 502 になっていないこと、`curl -sI https://freedomflight.jp/`
   にセキュリティヘッダが付くこと、リプレイのダウンロード、Status の Host Load を確認する

コード変更の種類に応じた影響範囲:

| 変更 | 必要な操作 |
|---|---|
| `app/` コード or テンプレ or CSS | `docker compose build ffs-website && up -d --force-recreate ffs-website` |
| `caddy/Caddyfile` のみ | `docker compose restart caddy` |
| `.env` | `docker compose up -d --force-recreate ffs-website` (`CADDY_*` / `*_WEBHOOK_UPSTREAM` を変えたら `caddy` も、`APP_UID` / `APP_GID` は `--build` も) |
| `docker-compose.yml` (ポート / ネットワーク) | `docker compose up -d --force-recreate` |

## 動作確認

```bash
# LAN から
curl -sk --resolve freedomflight.jp:<CADDY_HTTPS_PORT>:<HOST_LAN_IP> https://freedomflight.jp:<CADDY_HTTPS_PORT>/healthz
# → {"status":"ok"}

# 外部 (スマホ 4G 等) から
curl -s https://freedomflight.jp/healthz
```

## キャッシュ

HTTP handler は upstream (DCSSB / postgres) に直接触らず、**バックグラウンドタスクが
更新する in-memory cache** から値を返します。F5 連打で upstream が過負荷にならない設計:

| cache | interval | 用途 |
|---|---|---|
| `servers_cache` | 15s | Status カード、Services バー、Home live stats |
| `load_cache` | 60s | Server Load グラフ (Monitoring の書込周期と同じ) |
| `highscore_cache` | 300s | Leaderboard |
| `tracks_cache` | 60s | Replays 一覧 + Home の Replay 総数 |
| `campaign_cache` | 20s | `/campaign` の戦況 + Home のキャンペーンの行 |

`CachedValue` は最新 1 件のみ保持。上流障害時も直近成功値を serve 続行し、復旧時に
自動で差し替わるのでダウンタイムに強い。

## TLS 自動更新

Caddy v2 の `certmagic` が 30 日前に LE 証明書を自動更新。鍵は P-384 (`caddy/Caddyfile` の `key_type`。設定を変えると次の更新から効く)。証明書と ACME アカウントは
`caddy_data` docker volume に永続化。コンテナ再作成でも保持される。

更新の前提:
- Caddy 常時稼働 (`restart: unless-stopped`)
- ルータ NAPT 維持
- ファイアウォールで `CADDY_HTTP_PORT` / `CADDY_HTTPS_PORT` を許可
- DNS が当ホスト IP を指し続ける

## セキュリティ

- **Caddy の共通ヘッダ** (`caddy/Caddyfile` の `security_headers`、全サイトで import):
  `Strict-Transport-Security: max-age=31536000` (includeSubDomains / preload なし)、
  `X-Content-Type-Options: nosniff` / `X-Frame-Options: SAMEORIGIN` /
  `Referrer-Policy: strict-origin-when-cross-origin` (上流が返した値も上書き)、
  `Server` / `X-Powered-By` / `Via` は削除。上流が落ちているときなど Caddy 自身が返す
  エラー応答にも同じヘッダを付ける。ffs-website の応答にだけ
  `Content-Security-Policy-Report-Only` を付けている (違反はブラウザのコンソールに出るだけ)
- **ffs-website コンテナ**: 非 root (`APP_UID` / `APP_GID`、既定 10001) で動かし、
  ルート FS は read_only (書けるのは `/data` と tmpfs の `/tmp` だけ)、`cap_drop: ALL`、
  `no-new-privileges`、メモリと PID 数に上限
- **`/proxy/tracks`**: 本文をメモリに溜めずにストリーミングで中継する。同時ダウンロード数は
  全体で `TRACK_DOWNLOAD_CONCURRENCY` (既定 4)、接続元 1 つあたり `TRACK_DOWNLOAD_PER_CLIENT`
  (既定 2) までで、超えた分は 503 / 429 (Retry-After 付き)。読まずに接続を保つ・極端に遅い
  転送が枠を握り続けないよう、1 チャンクの送信が 5 分止まるか、5 分ごとの送信量が 5 MiB
  (平均約 17 KiB/s) を下回ったら打ち切る (利用者には途中で切れたダウンロードとして見える)。
  打ち切った接続元は 10 分間、接続元ごとの上限に数えたままにする
- **API 仕様は非公開**: `/docs` / `/redoc` / `/openapi.json` は無効

## トラブルシュート

| 症状 | 主な原因 | 対処 |
|---|---|---|
| `/status` でエラーパネル | DCSSB WebService 到達不可 or 401 | `.env` の `DCSSB_API_KEY` を姉妹 repo と揃え、bot restart |
| Server Load 空 / `DCSSB_DB_URL not configured` | DSN 未設定 | `.env` に `DCSSB_DB_URL=postgresql://...` を追加 |
| 特定サーバだけ Load 欠落 | 該当 agent の Monitoring 未稼働 (CAP_SYS_PTRACE 等) | 姉妹 repo の該当 bot コンテナに `cap_add: [SYS_PTRACE]` があるか確認 |
| ブラウザで TLS エラー | Caddyfile の `http://` 接頭が残っている / DNS 未伝播 | Caddyfile 修正 → `docker compose restart caddy` でログ確認 |
| mixed-content で CSS 読めず | uvicorn の `--forwarded-allow-ips` 未設定 | Dockerfile に `--forwarded-allow-ips=*` があるか確認 |
| 外部から繋がらない | UFW / ルータ NAPT / ISP 80 遮断 | `tcpdump -i any 'tcp port <CADDY_HTTP_PORT>'` で SYN 到達確認 |
| `docker compose up` が「… を .env に設定してください」で止まる | 必須の環境変数が未設定 | `.env.example` を見て `.env` に追記 |
| Fitbit トークンの保存で `Permission denied` | `./data` の所有者が `APP_UID:APP_GID` でない | `sudo chown -R 10001:10001 data` (値は `APP_UID:APP_GID`) |
| `/campaign` の戦況が「まだ届いていません」のまま | `FFS_CAMPAIGN_DIR` が違う / `status.json` を `APP_UID` が読めない / キャンペーンのサーバーがまだ書いていない | ログの `[cache:campaign]` を見る (何も無ければファイルが無い)。`.env` とファイルの権限を直して `docker compose up -d --force-recreate ffs-website` |
| `network ... _network not found` | 姉妹 compose 未起動 / project 名違い | `docker network ls` で実名確認、`docker-compose.yml` の `name:` を合わせる |

より詳しい運用上の注意は [.claude/skills/ffs-landing/SKILL.md](.claude/skills/ffs-landing/SKILL.md) を参照。

## ライセンス / クレジット

- 本体コード: FFS プロジェクト内部用、ライセンス未設定
- DCSServerBot: Special-K の実装、本 repo はその consumer
- Caddy / FastAPI / htmx / psycopg: 各 OSS の原ライセンスに従う
