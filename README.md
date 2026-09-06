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

## 🚀 使い方

### 1. 全成果物の一括ビルド

`data/slots.json` を更新した後、ルート直下で以下を実行します：

```bash
.venv/bin/python build.py
```

以下の 3 つの成果物が `dist/` に自動生成されます：

1. **`dist/llm_cost.png`**: 最新の比較棒グラフ画像（凡例右上配置）
2. **`dist/index.html`**: インタラクティブHTMLダッシュボード
3. **`dist/table.md`**: Qiita 貼り付け用 Markdown テーブル

### 2. ブラウザで確認する（HTMLダッシュボード）

`dist/index.html` をブラウザで直接開きます。

* **特徴**:
  * 最新の比較グラフ（`llm_cost.png`）を上部にプレビュー表示
  * 表の全カラム（No, プロバイダー, スロット, モデル名, Input単価, Output単価, 合計金額）で昇順・降順ソートが可能
  * プロバイダー別の絞り込みボタン（OpenAI, Anthropic, Google...）
  * インクリメンタル検索ボックス（モデル名・スロット名で即座にフィルタ）
  * 各社公式 Pricing ページへの外部リンク付き

### 3. Qiita 記事へ貼り付ける（Markdown テーブル）

`dist/table.md` を開くと、以下の 2 枚の表が生成されています。用途に応じてそのまま Qiita 記事にコピペできます：

* **表 1: プロバイダー & モデル順**（各社ごとに上位から下位へ並んだ整理表）
* **表 2: コストが安い順（昇順）**（合計価格が最も安いモデルから昇順に並んだ比較表）

### 4. 価格確認 & 公式URLのチェック

各スロットの最新単価と公式確認用 URL をターミナルに一覧表示します：

```bash
.venv/bin/python src/check_prices.py
```

### 5. スロット情報の更新（新世代モデルへの切り替え）

新世代モデルが登場した際は、チャットで AI に指示してください：
> 「Google の Flash スロットを Gemini 3.9 Flash ($0.8 / $4.0) に更新して」

AI は [AGENTS.md](file:///nfs/work/20260815_cost-graph/AGENTS.md) のプロトコルに従い、専用スクリプト `src/update_slot.py` で**旧モデルのアーカイブ退避**と `data/slots.json` の更新、ドキュメント同期、一括ビルド、Lint までを一貫して実行します。

手動で行う場合は以下を実行します：

```bash
.venv/bin/python src/update_slot.py --provider Google --slot Flash --model "Gemini 3.9 Flash" --input 0.8 --output 4.0
.venv/bin/python build.py
.venv/bin/python lint.py
```

### 6. コード & ドキュメントの品質検証 (Lint & Type Check)

Python スクリプトや Markdown ファイルを編集した際は、以下で lint を通します（Python は **Ruff** + **Pylance/Pyright**、Markdown は **markdownlint**）：

```bash
# 一括検証 (Ruff構文/フォーマット、Pylance型チェック、markdownlint)
.venv/bin/python lint.py

# 自動修復 (フォーマット崩れや行末空白などを一括修正)
.venv/bin/python lint.py --fix
```

---

## 💡 価格調査ルール（AGENTS.md）

詳細な調査プロトコルは [AGENTS.md](file:///nfs/work/20260815_cost-graph/AGENTS.md) を参照してください。

* 単位はすべて **1M (100万) tokens あたりの USD ($)**。
* キャッシュ割引、バッチ割引、長文ティア割増は除外した **標準レート（Base/On-Demand）** を採用。
* 中国系モデル等はドル（USD）建ての国際版表記を採用。
