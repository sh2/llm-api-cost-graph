# LLM API コスト可視化 & 調査管理ツール (27スロット体制)

主要 10 社の各クラス（上位・中位・下位）の最新モデル（計 27 スロット）の API 価格（100万 tokens あたりの Input / Cache Read / Output）を JSON で一元管理し、**標準比較グラフ（PNG）**、**コーディングエージェント実効コストグラフ**、**インタラクティブHTMLダッシュボード（リアルタイム試算シミュレーター付き）**、**Qiita投稿用Markdownテーブル**を自動生成するツールです。

* **ブランドカラー**: 比較の直感性を高めるため、各社のカラーは [Artificial Analysis](https://artificialanalysis.ai/) のグラフ配色に統一しています。
* **運用体制**: 人間はターミナル操作を一切行わず、AI への自然言語指示と成果物の活用のみで完結します。

---

## 📁 ディレクトリ構成

```text
20260815_cost-graph/
├── data/                      # データディレクトリ
│   ├── slots.json             # 【マスターデータ】全27スロットの定義・最新価格
│   └── archive.json           # 過去世代モデルの価格履歴アーカイブ
├── src/                       # 生成スクリプト群
│   ├── common.py              # 【共通モジュール】定数・計算式・データローダー＆検証
│   ├── graph.py               # グラフ画像生成 (dist/llm_cost_by_price.png, llm_cost_by_provider.png, llm_cost_agent_by_price.png)
│   ├── generate_html.py       # HTMLダッシュボード生成 (dist/index.html)
│   ├── generate_tables.py     # Qiita用Markdownテーブル生成 (dist/table.md)
│   ├── check_prices.py        # 各社公式PricingページURL＆スロット確認ツール
│   ├── update_slot.py         # スロット更新＆旧モデル自動アーカイブツール
│   ├── update_qiita.py        # Qiita 記事更新ツール (API v2・既定 dry-run)
│   └── templates/             # HTMLダッシュボードテンプレート
│       └── index.html         # インタラクティブUIテンプレート
├── tests/                     # 【ユニットテスト】計算・バリデーション・更新動作検証
│   ├── test_common.py         # コスト計算精度・フォーマット・データ検証テスト
│   ├── test_update_qiita.py   # Qiita 記事更新・履歴ローテーションテスト
│   └── test_update_slot.py    # スロット更新・アーカイブ自動退避テスト
├── dist/                      # 【ビルド生成物 (PNG 3枚のみ Git 追跡)】
│   ├── llm_cost_by_price.png  # コスト比較グラフ（標準価格順）
│   ├── llm_cost_by_provider.png # コスト比較グラフ（プロバイダー順）
│   ├── llm_cost_agent_by_price.png # コスト比較グラフ（コーディングエージェント実効コスト順）
│   ├── index.html             # インタラクティブHTMLダッシュボード（シミュレーター付き / git除外）
│   └── table.md               # Qiita貼り付け用Markdownテーブル（3枚 / git除外）
├── build.py                   # 全成果物の一括ビルドスクリプト
├── lint.py                    # Python & Markdown の Lint/Format/Type 一括チェック
├── pyproject.toml             # Ruff & Pylance (Pyright) 設定
├── .markdownlint.json         # markdownlint 設定
├── .env                       # Qiita API トークン用 (QIITA_TOKEN / 任意 / git除外)
├── .gitignore                 # Git 除外設定
├── AGENTS.md                  # 調査プロトコル & エージェント指示書
└── README.md                  # 本ドキュメント
```

---

## 🎯 10社 27 スロット一覧（2026年12月現在）

各プロバイダーに定義された**以下の 27 スロットの最新モデルのみ**を固定追跡します。

| No | プロバイダー | スロット名 (Slot) | 追跡モデル | 1M Input | 1M Cache | 1M Output | 標準合計 | Agent Cost ※ |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :-: |
| 1 | **OpenAI** | Luna | GPT-6 Luna | $0.10 | $0.01 | $0.50 | $0.60 | $1.265 |
| 2 | | Terra | GPT-6.1 Terra | $1.00 | $0.05 | $5.00 | $6.00 | $7.70 |
| 3 | | Sol | GPT-6.2 Sol | $2.00 | $0.10 | $10.00 | $12.00 | $15.40 |
| 4 | | Astra | GPT-6.3 Astra | $8.00 | $0.40 | $40.00 | $48.00 | $61.60 |
| 5 | **Anthropic** | Haiku | Claude Haiku 5.5 | $0.10 | $0.01 | $0.50 | $0.60 | $1.265 |
| 6 | | Sonnet | Claude Sonnet 5.6 | $2.00 | $0.10 | $10.00 | $12.00 | $15.40 |
| 7 | | Opus | Claude Opus 5.6 | $4.00 | $0.20 | $20.00 | $24.00 | $30.80 |
| 8 | | Fable | Claude Fable 5.2 | $8.00 | $0.20 | $40.00 | $48.00 | $41.80 |
| 9 | | Mythos | Claude Mythos 5.2 | $8.00 | $0.20 | $40.00 | $48.00 | $41.80 |
| 10 | **Google** | Flash-Lite | Gemini 3.5 Flash-Lite | $0.30 | $0.03 | $2.50 | $2.80 | $4.145 |
| 11 | | Flash | Gemini Helium | $1.50 | $0.075 | $7.50 | $9.00 | $11.55 |
| 12 | | Neon | Gemini 4 Neon | $3.00 | $0.15 | $15.00 | $18.00 | $23.10 |
| 13 | | Pro | Gemini 4 Carbon | $4.00 | $0.20 | $20.00 | $24.00 | $30.80 |
| 14 | **xAI** | Grok | Grok 5 Beta | $1.00 | $0.10 | $3.00 | $4.00 | $11.95 |
| 15 | **Meta** | Ember | Muse Ember 1.1 | $0.07 | $0.002 | $0.35 | $0.42 | $0.3905 |
| 16 | | Spark | Muse Spark 1.3 | $1.25 | $0.15 | $4.25 | $5.50 | $17.5875 |
| 17 | | Wonder | Muse Wonder 1.0 | $4.00 | $0.20 | $20.00 | $24.00 | $30.80 |
| 18 | **Moonshot AI** | Flash | Kimi K3.2 Flash | $0.30 | $0.006 | $1.20 | $1.50 | $1.314 |
| 19 | | Pro | Kimi K3.1 Pro | $2.00 | $0.20 | $10.00 | $12.00 | $25.30 |
| 20 | **Z.ai** | Flash | GLM-5.3-Flash | $0.15 | $0.03 | $0.50 | $0.65 | $3.295 |
| 21 | | Pro | GLM-5.4 | $1.40 | $0.26 | $4.40 | $5.80 | $28.68 |
| 22 | **Alibaba** | Flash | Qwen3.8-Flash | $0.15 | $0.016 | $0.47 | $0.62 | $1.8985 |
| 23 | | Max | Qwen4-Max | $1.50 | $0.075 | $4.50 | $6.00 | $10.50 |
| 24 | **DeepSeek** | Flash | DeepSeek-V4.1-Flash | $0.15 | $0.003 | $0.60 | $0.75 | $0.657 |
| 25 | | Pro | DeepSeek-V4-Pro | $0.66 | $0.022 | $1.98 | $2.64 | $3.531 |
| 26 | **Xiaomi** | Flash | MiMo-V2.6-Flash | $0.14 | $0.0028 | $0.28 | $0.42 | $0.5152 |
| 27 | | Pro | MiMo-V2.6-Pro | $0.435 | $0.0036 | $0.87 | $1.305 | $1.0959 |

*※ Agent Cost: 標準シナリオ（入力 100M トークン［キャッシュヒット 99.0% / 新規入力 1.0%］＋ 出力 350k トークン）における想定実行コスト（積極利用1日分、通常利用2〜3日分目安）。*

---

## 🔄 運用ワークフロー（AI 駆動）

本ツールでは、**人間がターミナルで Python コマンドを直接叩く必要はありません**。
日常の操作は **「チャットで AI に自然言語で指示する」**、**「変更を確認してコミットを指示する」**、そして **「生成された成果物を活用する」** ことだけで完結します。

### 📊 ワークフロー図解

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 人間（ユーザー）
    participant AI as 🤖 AI エージェント
    participant Tool as ⚙️ プロジェクトツール<br/>(update_slot / build / lint)
    participant Git as 📦 Git リポジトリ
    participant Artifacts as 📁 成果物 (dist/)

    Note over User,AI: 【1. 指示出し】
    User->>AI: チャットで自然言語指示<br/>「Google Flash を Gemini 3.9 Flash ($0.8/$4.0) に更新して」

    Note over AI,Tool: 【2. 自律バックグラウンド実行】
    AI->>Tool: ① スロット更新 & 旧モデル自動アーカイブ (src/update_slot.py)
    AI->>Tool: ② ドキュメント同期 (README.md, AGENTS.md)
    AI->>Tool: ③ 全成果物の一括ビルド (build.py)
    Tool-->>Artifacts: グラフ画像(PNG)・HTML・Qiita用表を自動生成
    AI->>Tool: ④ コード & ドキュメント品質検証 (lint.py)

    Note over User,AI: 【3. 完了報告 & 確認】
    AI->>User: 変更前後の差分・順位変動・最新グラフのサマリを報告

    Note over User,Git: 【4. コミット & Qiita 反映指示（必須）】
    User->>AI: 内容を確認し「コミットしてください」「Qiita を更新してください」と指示
    AI->>Git: git commit を実行 (明確な指示があるまでコミット禁止)
    AI->>Tool: 差分プレビュー (dry-run) → 許可後に update_qiita.py --apply

    Note over User,Artifacts: 【5. 成果物の活用】
    User->>Artifacts: dist/index.html をブラウザで開いて確認・分析
    User->>Artifacts: 必要に応じて dist/table.md を手動利用
```

---

### 👤 人間（ユーザー）が行うこと

人間が行う操作は以下の **3 ステップ** です：

#### 1. チャットで AI に指示する

モデルの世代交代、価格改定、新プロバイダー追加などが必要になったら、チャット欄で自然言語で指示します。

* **新モデルへの更新指示例**:
  > 「Google の Flash スロットを Gemini 3.9 Flash ($0.8 / $4.0) に更新して」
* **価格改定の反映指示例**:
  > 「Claude Sonnet 5 が値下げされたので Input $2.5 / Output $12.5 に更新して」
* **新プロバイダーの追加指示例（情報を指定する場合）**:
  > 「プロバイダーに Mistral AI を追加して。スロットは Large ($2.0/$6.0) と Small ($0.2/$0.6) の2枠。公式URLとAAカラーも反映してビルドして」
* **新プロバイダーの追加指示例（調査から丸投げする場合）**:
  > 「プロバイダーに Cohere を追加したいです。代表スロット構成案、最新価格、公式URL、AAブランドカラーを調べて反映して」
* **最新情報の調査依頼例**:
  > 「各社の最新 Pricing をチェックして、新モデルが出ていれば反映して」
* **再ビルド指示例**:
  > 「最新データでグラフと Qiita 用テーブルを再ビルドして」

AI は AGENTS.md のプロトコルに従い、**旧モデルのアーカイブ退避・マスター更新・カラー設定・ドキュメント同期・一括ビルド・品質検証 (Lint) までを自律的に全自動で完遂**し、結果を報告します。

#### 2. 内容を確認し、コミットや Qiita 更新を指示する

AI は安全のため**指示なしに勝手に Git コミットや Qiita 記事の本番反映を行わないポリシー**（自律コミット・自律公開の禁止）となっています。
AI からの完了報告と変更差分（および Qiita 記事更新の dry-run 差分）を確認し、問題がなければチャットで以下のように指示してください：

> 「コミットしてください」  
> 「Qiita を更新してください」

指示を受けた AI が `git commit` や `src/update_qiita.py --apply` を実行します。

#### 3. 生成された成果物を活用する

コミット前後を問わず、`dist/` ディレクトリに生成された最新成果物を用途に応じて利用できます：

* **ブラウザで確認・分析する**:
  * `dist/index.html` をブラウザで直接開きます。
  * 最新グラフ画像のプレビュー、全カラムでの昇順・降順ソート、プロバイダ絞り込み、インクリメンタル検索が利用できます。
* **Qiita 記事へ反映する**:
  * `src/update_qiita.py` による API v2 更新（既定 dry-run、許可後に `--apply`）を利用できます。
  * 手動で貼り付ける場合は、`dist/table.md` の 3 枚の表（**表 1: プロバイダー＆モデル順**、**表 2: 標準価格が安い順ランキング**、**表 3: コーディングエージェント実効コスト順ランキング**）をそのままコピー＆ペーストできます。

---

## 🛠️ CLI リファレンス（手動・開発者用）

AI が裏側で自動実行している各スクリプトは、開発や手動メンテナンス時にターミナルから直接実行することも可能です。

### 1. 全成果物の一括ビルド (`build.py`)

`data/slots.json` をもとに、`dist/` 配下の全成果物（グラフ画像・HTML・Qiita用表）を一括生成します：

```bash
.venv/bin/python build.py
```

* 出力: `dist/llm_cost_by_price.png` (価格順), `dist/llm_cost_by_provider.png` (プロバイダー順), `dist/llm_cost_agent_by_price.png` (エージェント順), `dist/index.html`, `dist/table.md`

### 2. スロット情報の更新 & 自動アーカイブ (`src/update_slot.py`)

旧モデル情報を `data/archive.json` に自動退避し、`data/slots.json` を新モデル情報に安全に更新します：

```bash
.venv/bin/python src/update_slot.py --provider Google --slot Flash --model "Gemini 3.9 Flash" --input 0.8 --cache-read 0.08 --output 4.0
```

### 3. コード & ドキュメントの品質検証 (`lint.py`)

Python（Ruff 構文/フォーマット、Pylance 静的型チェック）、Markdown（markdownlint）、データ整合性（slots & archive）、および pytest ユニットテストを一括実行・検証します：

```bash
# 一括検証
.venv/bin/python lint.py

# 自動修復 (フォーマット崩れや行末空白などを一括修正)
.venv/bin/python lint.py --fix
```

### 4. 価格確認 & 公式 URL のチェック (`src/check_prices.py`)

全スロットの最新単価と公式 Pricing ページ URL をターミナルに一覧表示します：

```bash
.venv/bin/python src/check_prices.py
```

### 5. Qiita 記事の更新 (`src/update_qiita.py`)

Qiita API v2 を用いて、ビルド済みの `dist/table.md` を Qiita 記事に反映します。**既定は dry-run（差分プレビューのみ）** で、`--apply` を付けた場合のみ記事を更新します（`QIITA_TOKEN` が環境変数または `.env` に必要）。

```bash
# 差分プレビュー（デフォルト: dry-run・安全）
.venv/bin/python src/update_qiita.py --summary "<変更内容>"

# 本番反映（ユーザー許可後）
.venv/bin/python src/update_qiita.py --summary "<変更内容>" --apply
```

※ 既定では既存記事の画像 URL を維持します。外部ホスティング URL に差し替える場合は `--image-base-url` を指定します。

---

## 📘 調査プロトコルと詳細仕様（AGENTS.md）

AI エージェントが遵守する厳格な行動規範や詳細プロトコルは、AGENTS.md に定義されています：

* **除外ポリシー**: OpenAI Pro モデル等の \$100 超え外れ値、キャッシュ書き込み・ストレージ料金、バッチ割引、長文ティア割増の除外基準（Cache Read 単価は採用）
* **調査プロトコル**: 一次情報源（公式 Pricing ページ）の優先順位、調査クエリ、1M tokens USD への正規化ルール
* **ブランドカラー基準**: Artificial Analysis（`https://artificialanalysis.ai/`）準拠の配色ルール
* **新規プロバイダー追加フロー**: スロット設計からスタイル・ドキュメント同期までの完全手順
* **品質管理 & Git / Qiita ポリシー**: Lint 必須要件、およびユーザー指示必須のコミット・Qiita 本番反映規約
