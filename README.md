# STS2-ModRegistry

Slay the Spire 2 の MOD について、**分類・共有の方針**と、**互換パッチ・連携プラグインの推奨情報**を集めた、JSON だけのデータベースです。サーバーもデータベースサービスもありません。`registry.json` を GitHub 上で管理します。

[Direct Party Sync](https://github.com/STS2-Modding/DirectPartySync)(DPS)とウェブサイトが同じ `registry.json` を読みますが、特定のツールに依存した形式ではなく、ほかのツールからも使えます。分類や推奨を足すだけなら、DPS を新しくする必要はありません。

## ウェブサイト

登録済みの MOD を、ブラウザーで検索・閲覧できます(日本語・英語)。

- サイト: https://sts2-modding.github.io/STS2-ModRegistry/
- データ(固定の配信パス): https://sts2-modding.github.io/STS2-ModRegistry/registry.json
- 作り方・翻訳の足し方: [web/README.md](web/README.md)

`main` へ変更が入ると、検証(`tools/validate.py`)とテストを通ったものだけが公開されます。失敗したときは、前回の公開がそのまま残ります。

## 中身

`registry.json` の形式は [schema/registry.schema.json](schema/registry.schema.json)(JSON Schema 2020-12)です。

**ルート**: `schema`(形式の版。今は 1)、`updated`(`YYYY-MM-DD`)、`baseLanguage`(基準の言語。今は `ja`)、`mods`、`recommendations`。

**`mods`**: MOD の情報。`id` と `name` 以外は省略できます。

| 項目 | 内容 |
|---|---|
| `id` | このレジストリでの ID。`manifestIds` がない古い項目では、MOD のマニフェストの `id` と同じです |
| `manifestIds` | MOD のマニフェストの `id` の一覧。不明なら `null`。省略した項目は、`id` がマニフェストの `id` です。Workshop の項目に複数の MOD が入っているときは、すべて書きます |
| `manifestSource` | `manifestIds` を読んだ場所。`installed`(導入済みのファイル)か `repository`(公開リポジトリ) |
| `classifiedBy` | 分類をした者。`human`(人。確認済みの項目。省略時の値)、`ai`(AI がタイトル・タグ・説明文の意味から判定)、`rules`(語句の規則による推定)。`ai` と `rules` は確認済みになりません |
| `confidence` | AI の確度(`high` / `medium`)。確度が低い判定は行わず、`unclassified` のままにします |
| `secondaryCategories` | 主な機能のほかにある機能(最大 2 つ)。何かの判断には使いません |
| `suggestedSyncPolicy` | AI による `syncPolicy` の提案。人が確認するまでは提案で、DPS は `syncPolicy` として使わず、必須にもしません |
| `manifestStatus` | `manifestIds` の確かさ(分類の確かさとは別に管理)。`confirmed`(MOD のファイルから読んだ、または人が確認)、`inferred`(リポジトリの名前などからの推定)、`unverified`。`manifestIds` があるときは必須 |
| `classification` | 分類の確かさ。`confirmed`(人が確認。省略時の値)、`inferred`(タグや説明文からの推定)、`unverified`(未確認)。`confirmed` でない項目には `syncPolicy` を付けられず、`id` は `ws-<Workshop アイテムの ID>` にします(`manifestIds` と同じ形の ID と取り違えないためです) |
| `name` | MOD の名前(固有名詞なので翻訳しません) |
| `category` | 分類(下の表) |
| `syncPolicy` | 共有の方針(下の表) |
| `sources` | 配布元。`steamWorkshop`(`publishedFileId`、`url`)、`nexus`(`modId`、`url`)、`github`(`repository` = `owner/name`)。すべて省略可 |
| `versions` | 分類・方針が当てはまる MOD の版の範囲 |
| `reason` | その分類にした理由(多言語の文) |
| `verifiedGame` | 確認したゲームの版の一覧 |

**`recommendations`**: 推奨情報。

| 項目 | 内容 |
|---|---|
| `id` | 推奨情報の ID |
| `targets` | 対象の MOD(複数ならすべてが入っているとき)。それぞれ `id` と、省略できる版の範囲 `versions` |
| `game` | 対象のゲームの版の範囲(省略可) |
| `recommend` | 推奨する MOD・パッチ・プラグイン。`id`、`name`、`kind`(`mod` / `patch` / `plugin`)、`versions`(動作するとされる導入版の範囲。省略可)、`sources`(`mods` と同じ形)、`latest`(最新の公開版。省略可。下) |
| `severity` | 重要度(下の表) |
| `reason` | 推奨する理由(多言語の文) |
| `fixedIn` | 上流の MOD が修正済みになる条件(省略可)。`id` と `versions` の組の並び。どれか 1 つの MOD がその範囲の版で入っていれば、パッチはもう要りません。導入済みのパッチには「無効にするか削除できます」と案内します |

**`recommend.latest`**(パッチ・プラグインの最新の公開版。リリースごとに更新します):

| 項目 | 内容 |
|---|---|
| `version` | 最新の公開版(`1.0.0` のような 1 つの版。`recommend.versions` が受け入れる版) |
| `releasePage` | リリースページ。`https://github.com/<owner>/<repository>/releases` で始まる https のページだけ |
| `game` | 対応するゲームの版の範囲(省略可) |
| `targets` | 対応する対象 MOD の版の範囲。`id` と `versions` の組の並び(省略可) |
| `pluginApi` | 対応する DPS プラグイン API の範囲。プラグインの `kind` のときだけ(例: `>=0.2 <0.3`) |
| `severity` / `reason` | 更新するときの重要度と理由(省略すると、推奨情報の `severity` と `reason`) |

`latest` に書いた範囲に、プレイヤーの環境(ゲーム、対象 MOD、プラグイン API)が当てはまらないときは、DPS はその版への更新を案内しません。書かなかった範囲は制限になりません。

**DPS の案内**: 推奨先が未導入なら「導入のおすすめ」、導入済みの版が `recommend.versions` に入らなければ「互換性の警告」、入っていて環境に合う新しい版があれば「更新のお知らせ」、`fixedIn` に当たれば「もう不要」と表示します。最新の版を使っていれば何も表示しません。ホストに参加するときは、最新版よりホストと同じ版を優先します。更新・削除を自動で行うことはなく、更新の有無で参加を拒否することもありません。

**食い違い**: 同じ MOD(同じ Manifest ID)の項目のうち、最も確かなものどうしで分類や同期の方針が一致しないときは、登録の順番では決めず「要確認」にします(`python tools/validate.py` が件数を表示し、サイトに表示され、DPS はその MOD の分類にその項目を使いません)。確かさは、分類と `manifestIds` のうち低いほうで比べます。Workshop のアイテムの項目が、別の Manifest ID の MOD を挙げているときも要確認です。

**互換性**: `schema` は 1 のままです。追加した項目はすべて省略でき、知らない項目を読み飛ばす DPS(古い版)も、これまで通りに読めます。
**版の範囲**は `>=0.115.0 <1.0` のように、比較(`<` `<=` `>` `>=` `=`)を空白でつなぎます。すべてが成り立つ範囲です。

**多言語の文**(`reason`)は `{ "ja": "...", "en": "..." }` の形です。言語のタグ(`ja`、`en`、`pt-BR` など)は自由で、コードに言語の一覧はありません。`baseLanguage` の文は必須で、`baseLanguage` が `en` 以外のときは `en` も付けることをお勧めします(必須ではありません)。1 つの文は 300 文字までです。翻訳を足すには、言語のキーを足すだけです。

## 分類(`category`)

| `category` | 内容 |
|---|---|
| `gameplay` | ゲーム性変更 |
| `content` | 追加コンテンツ |
| `library` | ライブラリ・フレームワーク |
| `compatibility` | 互換性補正・修正パッチ |
| `character-skin` | キャラクタースキン |
| `card-skin` | カードスキン |
| `voice` | ボイス |
| `audio` | 効果音・BGM |
| `interface` | UI 改善 |
| `utility` | 個人用ツール |
| `unclassified` | 未分類 |

## 共有の方針(`syncPolicy`)

| `syncPolicy` | 内容 |
|---|---|
| `shared` | 既定で共有する |
| `optional` | 既定では共有しない。プレイヤーが選んで共有できる |
| `local` | 各プレイヤーが自分で使うもの。共有する必要がない |

## 重要度(`severity`)

| `severity` | 内容 |
|---|---|
| `critical` | 同期ずれや進行不能など、重大な既知の不具合への対策 |
| `recommended` | 互換性・動作安定性の改善 |
| `optional` | 設定同期や外観共有などの任意機能 |

## 配布用のファイル

`python tools/build_dist.py` が `registry.json` を検証してから、`dist/registry.json` と `dist/registry.schema.json` を書きます。DPS はこの `dist/` の固定のパスから読みます(`dist/` は Git には含めません)。

## ライセンス

MIT License(`LICENSE`)。Copyright (c) 2026 LoserCorgi。

## English

A JSON-only registry of Slay the Spire 2 MOD classification, sync policy and compatibility/recommendation info, read by Direct Party Sync (DPS) and a website from the same `registry.json` (format: `schema/registry.schema.json`).

- Localized text is an object `{ "<language tag>": "text" }` with any tags. It must contain `baseLanguage` (currently `ja`); `en` is recommended when the base is not `en`. To add a translation, add another language key; no code change is needed.
- `category`: gameplay, content, library, compatibility, character-skin, card-skin, voice, audio, interface, utility, unclassified. `syncPolicy`: `shared` (shared by default), `optional` (off by default, the player may share), `local` (each player's own, no need to share).
- Patches and plugins can carry `recommend.latest` (newest release: `version`, `releasePage` on github.com/.../releases, `game`, `targets`, `pluginApi` for plugins only, `severity`, `reason`) and a recommendation can carry `fixedIn` (the upstream MOD versions that make the patch unnecessary). All are optional and additive, so `schema` stays 1 and older readers keep working. DPS offers an update only when the release matches the player's game, MODs and plugin API; it never installs, updates or removes anything and never refuses a player for this.
- Version ranges are space-separated comparisons such as `>=0.115.0 <1.0`; all must hold.
- Validate with `python -I -B tools/validate.py`; `python tools/build_dist.py` writes `dist/registry.json` and `dist/registry.schema.json`.
- License: MIT.
