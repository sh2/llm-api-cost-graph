# LLM API コスト可視化 & 調査管理ツール (22スロット体制)

主要 9 社の各クラス（上位・中位・下位）の最新モデル（計 22 スロット）の API 価格（100万 tokens あたりの Input / Output）を JSON で一元管理し、**比較グラフ（PNG）**、**インタラクティブHTMLダッシュボード**、**Qiita投稿用Markdownテーブル**を自動生成するツールです。

---

## 📁 ディレクトリ構成

```text
20260815_cost-graph/
├── data/                      # データディレクトリ
│   ├── slots.json             # 【マスターデータ】全22スロットの定義・最新価格
│   └── archive.json           # 過去世代モデルの価格履歴アーカイブ
├── src/                       # 生成スクリプト群
│   ├── graph.py               # グラフ画像生成 (dist/llm_cost.png)
│   ├── generate_html.py       # HTMLダッシュボード生成 (dist/index.html)
│   ├── generate_tables.py     # Qiita用Markdownテーブル生成 (dist/table.md)
│   ├── check_prices.py        # 各社公式PricingページURL＆スロット確認ツール
│   └── update_slot.py         # スロット更新＆旧モデル自動アーカイブツール
├── dist/                      # 【ビルド生成物 (git除外)】
│   ├── llm_cost.png           # コスト比較グラフ画像
│   ├── index.html             # インタラクティブHTMLダッシュボード（閲覧用）
│   └── table.md               # Qiita貼り付け用Markdownテーブル（2枚）
├── build.py                   # 全成果物の一括ビルドスクリプト
├── lint.py                    # Python & Markdown の Lint/Format/Type 一括チェック
├── pyproject.toml             # Ruff & Pylance (Pyright) 設定
├── .markdownlint.json         # markdownlint 設定
├── .gitignore                 # Git 除外設定
├── AGENTS.md                  # 調査プロトコル & エージェント指示書
└── README.md                  # 本ドキュメント
```

---

## 🎯 9社 22 スロット一覧（2026年9月現在）

各プロバイダーに定義された**以下の 22 スロットの最新モデルのみ**を固定追跡します。

| No | プロバイダー | スロット名 (Slot) | 追跡モデル | 1M Input | 1M Output | 合計 |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: |
| 1 | **OpenAI** | Astra | GPT-6 Astra | $10.00 | $50.00 | $60.00 |
| 2 | | Sol | GPT-5.6 Sol | $4.00 | $20.00 | $24.00 |
| 3 | | Terra | GPT-5.6 Terra | $2.00 | $12.00 | $14.00 |
| 4 | | Luna | GPT-5.6 Luna | $0.20 | $1.20 | $1.40 |
| 5 | **Anthropic** | Mythos | Claude Mythos 5.1 | $10.00 | $50.00 | $60.00 |
| 6 | | Fable | Claude Fable 5.1 | $10.00 | $50.00 | $60.00 |
| 7 | | Opus | Claude Opus 5 | $5.00 | $25.00 | $30.00 |
| 8 | | Sonnet | Claude Sonnet 5 | $3.00 | $15.00 | $18.00 |
| 9 | | Haiku | Claude Haiku 4.5 | $1.00 | $5.00 | $6.00 |
| 10 | **Google** | Pro | Gemini 3.1 Pro Preview | $2.00 | $12.00 | $14.00 |
| 11 | | Flash | Gemini 3.8 Flash | $0.75 | $3.75 | $4.50 |
| 12 | | Flash-Lite | Gemini 3.5 Flash-Lite | $0.30 | $2.50 | $2.80 |
| 13 | **xAI** | Grok | Grok 4.6 | $2.00 | $6.00 | $8.00 |
| 14 | **Meta** | Muse Spark | Muse Spark 1.3 | $1.25 | $4.25 | $5.50 |
| 15 | | Contributor | Muse Spark 1.3 Contributor | $0.10 | $0.20 | $0.30 |
| 16 | **Moonshot AI** | Kimi | Kimi K3 | $3.00 | $15.00 | $18.00 |
| 17 | **Z.ai** | GLM | GLM-5.3 | $1.40 | $4.40 | $5.80 |
| 18 | | GLM-Flash | GLM-5.3-Flash | $0.15 | $0.50 | $0.65 |
| 19 | **Alibaba** | Max | Qwen3.8-Max | $2.00 | $6.00 | $8.00 |
| 20 | | Flash | Qwen3.8-Flash | $0.15 | $0.45 | $0.60 |
| 21 | **DeepSeek** | Pro | DeepSeek-V4-Pro | $0.435 | $0.87 | $1.305 |
| 22 | | Flash | DeepSeek-V4-Flash | $0.14 | $0.28 | $0.42 |

---

## 🔄 運用ワークフロー（AI 駆動）

本ツールでは、**人間がターミナルで Python コマンドを直接叩く必要はありません**。
日常の操作は **「チャットで AI に自然言語で指示する」** ことと、**「生成された成果物を活用する（ブラウザ閲覧 / Qiita へ貼り付け）」** ことだけで完結します。

### 📊 ワークフロー図解

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 人間（ユーザー）
    participant AI as 🤖 AI エージェント
    participant Tool as ⚙️ プロジェクトツール<br/>(update_slot / build / lint)
    participant Artifacts as 📁 成果物 (dist/)

    Note over User,AI: 【1. 指示出し】
    User->>AI: チャットで自然言語指示<br/>「Google Flash を Gemini 3.9 Flash ($0.8/$4.0) に更新して」

    Note over AI,Tool: 【2. 自律バックグラウンド実行】
    AI->>Tool: ① スロット更新 & 旧モデル自動アーカイブ (src/update_slot.py)
    AI->>Tool: ② ドキュメント同期 (README.md)
    AI->>Tool: ③ 全成果物の一括ビルド (build.py)
    Tool-->>Artifacts: グラフ画像(PNG)・HTML・Qiita用表を自動生成
    AI->>Tool: ④ 品質検証 (lint.py: Ruff / Pylance / markdownlint)

    Note over User,AI: 【3. 完了報告】
    AI->>User: 変更前後の差分・順位変動・最新グラフのサマリを報告

    Note over User,Artifacts: 【4. 成果物の活用】
    User->>Artifacts: dist/index.html をブラウザで開いて確認・分析
    User->>Artifacts: dist/table.md を Qiita 記事へコピペ
```

---

### 👤 人間（ユーザー）が行うこと

人間が行う操作は以下の **2 つだけ** です：

#### 1. チャットで AI に指示する

モデルの世代交代や価格改定、調査が必要になったら、チャット欄で自然言語で AI に指示します。

* **新モデルへの更新指示例**:
  > 「Google の Flash スロットを Gemini 3.9 Flash ($0.8 / $4.0) に更新して」
* **価格改定の反映指示例**:
  > 「Claude Sonnet 5 が値下げされたので Input $2.5 / Output $12.5 に更新して」
* **最新情報の調査依頼例**:
  > 「各社の最新 Pricing をチェックして、新モデルが出ていれば反映して」
* **再ビルド指示例**:
  > 「最新データでグラフと Qiita 用テーブルを再ビルドして」

AI は [AGENTS.md](file:///nfs/work/20260815_cost-graph/AGENTS.md) のプロトコルに従い、**旧モデルのアーカイブ退避・マスター更新・ドキュメント同期・一括ビルド・品質検証 (Lint) までを自律的に全自動で完遂**し、結果を報告します。

#### 2. 生成された成果物を活用する

AI の完了報告後、`dist/` ディレクトリに生成された成果物を用途に応じて利用します。

* **ブラウザで確認・分析する**:
  * `dist/index.html` をブラウザで直接開きます。
  * 最新グラフ画像のプレビュー、全カラムでの昇順・降順ソート、プロバイダ絞り込み、インクリメンタル検索が利用できます。
* **Qiita 記事へ貼り付ける**:
  * `dist/table.md` を開きます。
  * 用途に合わせて、生成済みの 2 枚の表（**表 1: プロバイダー順**、**表 2: 合計コストが安い順**）をそのまま Qiita 記事へコピー＆ペーストできます。

---

## 🛠️ CLI リファレンス（手動・開発者用）

AI が裏側で自動実行している各プログラムは、開発や手動メンテナンス時にターミナルから直接実行することも可能です。

### 1. 全成果物の一括ビルド (`build.py`)

`data/slots.json` をもとに、`dist/` 配下の全成果物（グラフ画像・HTML・Qiita用表）を一括生成します：

```bash
.venv/bin/python build.py
```

* 出力: `dist/llm_cost.png`, `dist/index.html`, `dist/table.md`

### 2. スロット情報の更新 & 自動アーカイブ (`src/update_slot.py`)

旧モデル情報を `data/archive.json` に自動退避し、`data/slots.json` を新モデル情報に安全に更新します：

```bash
.venv/bin/python src/update_slot.py --provider Google --slot Flash --model "Gemini 3.9 Flash" --input 0.8 --output 4.0
```

### 3. コード & ドキュメントの品質検証 (`lint.py`)

Python（Ruff 構文/フォーマット、Pylance 静的型チェック）および Markdown（markdownlint）を一括検証します：

```bash
# 一括検証
.venv/bin/python lint.py

# 自動修復 (フォーマット崩れや行末空白などを一括修正)
.venv/bin/python lint.py --fix
```

### 4. 価格確認 & 公式 URL のチェック (`src/check_prices.py`)

全 22 スロットの最新単価と公式 Pricing ページ URL をターミナルに一覧表示します：

```bash
.venv/bin/python src/check_prices.py
```

---

## 💡 価格調査ルール（AGENTS.md）

詳細な調査プロトコルは [AGENTS.md](file:///nfs/work/20260815_cost-graph/AGENTS.md) を参照してください。

* 単位はすべて **1M (100万) tokens あたりの USD ($)**。
* キャッシュ割引、バッチ割引、長文ティア割増は除外した **標準レート（Base/On-Demand）** を採用。
* 中国系モデル等はドル（USD）建ての国際版表記を採用。
