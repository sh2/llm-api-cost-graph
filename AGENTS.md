# AGENTS.md - LLM API コスト調査 & 管理プロトコル

本リポジトリは、主要 LLM の API 価格（100万トークンあたりの Input / Cache Read / Output 単価）を調査・管理し、標準比較グラフおよびコーディングエージェント想定実効コスト比較グラフ・HTMLダッシュボード・Qiita用テーブルを生成するためのプロジェクトです。

AI エージェントが本プロジェクトで作業を行う際は、以下のルールとプロトコルを厳格に遵守してください。

---

## 1. 調査対象と除外ポリシー

### 対象プロバイダー（10社）

1. OpenAI
2. Anthropic
3. Google
4. xAI
5. Meta
6. Moonshot AI
7. Z.ai
8. Alibaba
9. DeepSeek
10. Xiaomi

### 除外対象

* **OpenAI の Pro モデル**（例: GPT-5.2 Pro, GPT-5.4 Pro/5.5 Pro 等の $100 超え高額モデル）はグラフの比較性を損なうため除外。
* **長文ティア割増**（200k+ / 272k+ 超過時の割増レート）は除外（標準レートのみ採用）。
* **キャッシュ書き込み・ストレージ料金**（Cache Write / Cache Creation / Storage fee）はエージェントループにおいて Cache Read が支配的（95%以上）であるため除外（Cache Read 単価のみ採用）。
* **DeepSeek の日付サフィックス（`-MMDD` 等）のみのマイナー更新**は、API 価格に変更がない限りスロット名・モデル名ともに変更なし（据え置き）とする。

---

## 2. 固定スロット制（全 27 スロット）の定義

モデル名で無制限に行を増やすのではなく、各プロバイダーに定義された**以下の 27 スロット（クラス枠）の最新モデルのみ**を追跡します。新世代モデルが登場した場合は、該当スロットの中身を置き換えます。

| No | プロバイダー | スロット名 (Slot) | 説明 / 位置づけ | 現在の対象モデル (2026年12月基準) | 1M Input | 1M Cache | 1M Output |
| :-: | :--- | :--- | :--- | :--- | :-: | :-: | :-: |
| 1 | **OpenAI** | `Luna` | 下位・超軽量最安 | GPT-6 Luna | $0.10 | $0.01 | $0.50 |
| 2 | | `Terra` | 中位・バランス | GPT-6.1 Terra | $1.00 | $0.05 | $5.00 |
| 3 | | `Sol` | 上位・高性能 | GPT-6.2 Sol | $2.00 | $0.10 | $10.00 |
| 4 | | `Astra` | 最上位・フロンティア | GPT-6.3 Astra | $8.00 | $0.40 | $40.00 |
| 5 | **Anthropic** | `Haiku` | 下位・高速軽量 | Claude Haiku 5.5 | $0.10 | $0.01 | $0.50 |
| 6 | | `Sonnet` | 主力実用型 | Claude Sonnet 5.6 | $2.00 | $0.10 | $10.00 |
| 7 | | `Opus` | 上位推論 | Claude Opus 5.6 | $4.00 | $0.20 | $20.00 |
| 8 | | `Fable` | 上位・フロンティア | Claude Fable 5.2 | $8.00 | $0.20 | $40.00 |
| 9 | | `Mythos` | 最上位・研究向け | Claude Mythos 5.2 | $8.00 | $0.20 | $40.00 |
| 10 | **Google** | `Flash-Lite` | 下位・超軽量 | Gemini 3.5 Flash-Lite | $0.30 | $0.03 | $2.50 |
| 11 | | `Flash` | 主力バランス型 | Gemini Helium | $1.50 | $0.075 | $7.50 |
| 12 | | `Neon` | 中上位・バランス型 | Gemini 4 Neon | $3.00 | $0.15 | $15.00 |
| 13 | | `Pro` | 上位推論・長文 | Gemini 4 Carbon | $4.00 | $0.20 | $20.00 |
| 14 | **xAI** | `Grok` | 主力モデル (1スロット) | Grok 5 Beta | $1.00 | $0.10 | $3.00 |
| 15 | **Meta** | `Ember` | 下位・超軽量 | Muse Ember 1.1 | $0.07 | $0.002 | $0.35 |
| 16 | | `Spark` | 標準モデル | Muse Spark 1.3 | $1.25 | $0.15 | $4.25 |
| 17 | | `Wonder` | 上位・フロンティア | Muse Wonder 1.0 | $4.00 | $0.20 | $20.00 |
| 18 | **Moonshot AI** | `Flash` | 下位・軽量 | Kimi K3.2 Flash | $0.30 | $0.006 | $1.20 |
| 19 | | `Pro` | 主力・上位モデル | Kimi K3.1 Pro | $2.00 | $0.20 | $10.00 |
| 20 | **Z.ai** | `Flash` | 下位・軽量 | GLM-5.3-Flash | $0.15 | $0.03 | $0.50 |
| 21 | | `Pro` | 主力・上位モデル | GLM-5.4 | $1.40 | $0.26 | $4.40 |
| 22 | **Alibaba** | `Flash` | 下位・軽量 | Qwen3.8-Flash | $0.15 | $0.016 | $0.47 |
| 23 | | `Max` | 最上位 | Qwen4-Max | $1.50 | $0.075 | $4.50 |
| 24 | **DeepSeek** | `Flash` | 下位・最安 (Off-peak) | DeepSeek-V4.1-Flash | $0.15 | $0.003 | $0.60 |
| 25 | | `Pro` | 上位・推論 (Off-peak) | DeepSeek-V4-Pro | $0.66 | $0.022 | $1.98 |
| 26 | **Xiaomi** | `Flash` | 下位・軽量最安 | MiMo-V2.6-Flash | $0.14 | $0.0028 | $0.28 |
| 27 | | `Pro` | 上位・推論フラグシップ | MiMo-V2.6-Pro | $0.435 | $0.0036 | $0.87 |

---

## 3. 価格調査の標準プロトコル

エージェントがモデルのコストを調査・確認する際は、以下の手順に従ってください。

### ① 情報源の優先順位

1. **各社公式 Pricing ページ（一次情報）**
   * OpenAI: `https://openai.com/api/pricing/`
   * Anthropic: `https://platform.claude.com/docs/en/about-claude/pricing`
   * Google: `https://ai.google.dev/gemini-api/docs/pricing`
   * xAI: `https://docs.x.ai/developers/models`
   * Meta: `https://dev.meta.ai/docs/pricing-rate-limits`
   * Kimi: `https://platform.kimi.ai/docs/pricing/chat`
   * Z.ai: `https://docs.z.ai/guides/overview/pricing`
   * Qwen: `https://www.qwencloud.com/models`
   * DeepSeek: `https://api-docs.deepseek.com/quick_start/pricing/`
   * Xiaomi: `https://mimo.mi.com/docs/en-US/price/pay-as-you-go`
2. **公式ブログ / リリースノート（発表直後の新モデル）**
3. **LiteLLM DB（補助・ダブルチェック用）**

### ② 調査クエリの標準パターン

Web 検索ツールを使用する場合は、以下の形式でノイズを排除して検索してください：
`"<モデル名>" ("pricing" OR "cost") ("1M tokens" OR "per million")`

### ③ 単価の正規化（ノーマライズ）ルール

* **単位**: すべて **1M (100万) tokens あたりの USD ($)** に統一する。
  * 1 token 単価表記の場合: $\times 1,000,000$
  * 1k (1,000) tokens 単価表記の場合: $\times 1,000$
  * 中国系プロバイダー等で人民元と米ドルが併記されている場合: **米ドル (USD) 表記を採用**。
* **採用するレート**:
  * **標準（Standard / On-Demand）の Input / Output 単価**を採用。
  * **キャッシュ読み込み単価（Prompt Cache Read）**：キャッシュヒット時の 1M tokens 単価（USD）を採用。未対応のプロバイダーは通常 Input 単価と同額（割引なし）として扱う。
  * 期限付きプロモーション価格（例: 年末までの導入割引等）がある場合は、**現在有効な実効単価**を採用し、備考（Note）に記載。
  * Thinking / Reasoning トークンは Output 単価と同額として扱う。
* **除外するノイズ**:
  * キャッシュ書き込み（Cache Write / Cache Creation）およびストレージ料金（エージェントループでは Cache Read が 95% 以上を占めるため）
  * バッチ・フレックス割引（Batch API / Flex）
  * ファストモード等の割増レート
  * 長文ティア（200k+ / 272k+ 等の割増）

### ④ コーディングエージェント標準シナリオ（100M Input 規模）

コーディングエージェント（Cline, Cursor, Claude Code, Windsurf 等）における中規模タスク群や集中的な自律稼働（積極利用での1日分、または通常利用の2〜3日分）を想定した実効コストを以下の正規化基準で算出します：

* **基準パラメータ**:
  * **総入力 ($T_{\text{in}}$)**: **100,000,000 tokens** (100M tokens, 約30〜40タスク / 積極利用1日分、通常利用2〜3日分に相当)
    * **キャッシュヒット入力**: **99,000,000 tokens** (99M tokens, ヒット率 99.0%)
    * **新規入力（キャッシュミス）**: **1,000,000 tokens** (1M tokens, ミス率 1.0%)
  * **総出力 ($T_{\text{out}}$)**: **350,000 tokens** (350k tokens, 入力の 0.35%)
* **算出式**:
  $$\text{Agent Cost} = 99 \times P_{\text{cache\_read}} + 1 \times P_{\text{input}} + 0.35 \times P_{\text{output}}$$

### ⑤ ブランドカラーの準拠ルール（Artificial Analysis 準拠）

グラフや HTML ダッシュボードで使用する各プロバイダーのブランドカラーは、**Artificial Analysis（`https://artificialanalysis.ai/`）のグラフ配色に統一**します。

* **参照先**: `https://artificialanalysis.ai/` のプロバイダー/モデル比較チャートで使われているカラーコード（Hex）
* **定義先**:
  * `src/common.py` の `PROVIDER_COLORS`
* **新規プロバイダー追加時**:
  1. `artificialanalysis.ai` 上で割り当てられているカラーコード（Hex）を最優先で採用・設定する。
  2. 万が一 AA に未掲載のプロバイダーの場合は、公式ロゴ等のブランドカラーを暫定設定し、AA 掲載時に同期する。

---

## 4. データ更新とスロット切り替えプロトコル

スロットのモデルを新世代に置き換える、または単価を更新する際は、**以下の 6 ステップを漏れなく順序通りに実行してください**。

### 【スロット更新時の必須実行フロー（6ステップ）】

1. **ステップ 1: パラメータの確認と正規化**
   * プロバイダー名、スロット名（27スロット中の対象）、新モデル名、Input単価、Cache Read単価、Output単価（単位: 1M tokens USD）、公式URL、備考を確認。
2. **ステップ 2: スロット更新 & 旧モデル自動アーカイブの実行**
   * 補助ツール `src/update_slot.py` を実行します。
   * これにより、**現行の旧モデル情報が `data/archive.json` に退避日（`archived_date`）付きで自動保存**され、`data/slots.json` が安全に更新されます。

     ```bash
     .venv/bin/python src/update_slot.py --provider <Provider> --slot <Slot> --model "<Model>" --input <InPrice> [--cache-read <CachePrice> | --no-cache] --output <OutPrice> [--ref "<URL>"] [--note "<Note>"]
     ```

3. **ステップ 3: ドキュメントの同期**
   * `README.md` の「10社 27 スロット一覧」テーブルおよび `AGENTS.md`（Section 2）の該当行を新モデル情報に更新します。
4. **ステップ 4: 全成果物の一括ビルド**
   * ルート直下で以下を実行し、全成果物を最新化・同期します：

     ```bash
     .venv/bin/python build.py
     ```

   * これにより、`dist/llm_cost_by_price.png`、`dist/llm_cost_by_provider.png`、`dist/llm_cost_agent_by_price.png`、`dist/index.html`、`dist/table.md` が一括再生成されます。
5. **ステップ 5: コード & ドキュメントの品質検証 (Lint)**
   * 以下を実行し、Ruff、Pylance 型チェック、markdownlint がすべて PASS することを確認します：

     ```bash
     .venv/bin/python lint.py
     ```

6. **ステップ 6: ユーザーへの完了報告**
   * 更新前後のモデル名・単価の差分、Qiita用テーブル（`dist/table.md`）の順位変動、最新グラフのサマリをユーザーに報告します。
   * Qiita 記事を更新する場合は、まず dry-run で差分を確認し、**ユーザーの明示的な許可後に** `--apply` を付けて反映します：

     ```bash
     # 差分プレビュー（デフォルト: dry-run）
     .venv/bin/python src/update_qiita.py --summary "<変更内容>"

     # ユーザー許可後に本番反映（QIITA_TOKEN が必要）
     .venv/bin/python src/update_qiita.py --summary "<変更内容>" --apply
     ```

   * ※ Qiita API v2 には画像アップロード API がないため、既定では既存の画像 URL を維持します。外部ホスティング URL に差し替える場合は `--image-base-url` を指定します。

### 価格調査補助ツール

各社公式 Pricing ページを一括確認したい場合は、以下を実行してください：

```bash
.venv/bin/python src/check_prices.py
```

---

## 5. 新規プロバイダー・スロット追加プロトコル

新しい LLM プロバイダーや新規スロットを追加する際は、以下の手順に従って関連ファイルを同期してください。

### ① スロット設計と価格調査

1. **スロットの選定**: 各社のラインナップから「フラグシップ（上位推論）」、「主力（中位バランス）」、「軽量・最安（下位）」などの代表的な 1〜3 枠を決定します。
2. **単価の調査と正規化**: 本ドキュメントの「3. 価格調査の標準プロトコル」に基づき、公式 Pricing ページ（一次情報）から 1M tokens あたりの USD 単価を取得・正規化します。

### ② データ追加 (`data/slots.json`)

`data/slots.json` のスロット配列に新しいスロット定義（provider, slot, model, input_cost_per_1m, output_cost_per_1m, reference_url, note）を追加します。

### ③ 表示・スタイル設定の同期

1. **ブランドカラーの追加**:
   * `src/common.py` の `PROVIDER_COLORS` に Artificial Analysis（`https://artificialanalysis.ai/`）のカラーコード（Hex）を追加します。
2. **表示順序リストの追加**:
   * `src/common.py` の `PROVIDER_ORDER` リスト内の適切な位置にプロバイダー名を追加します。
   * ※ これにより、グラフ生成・HTMLダッシュボード・Markdown表の全成果物に自動反映されます。

### ④ ドキュメントの同期

1. **AGENTS.md**: Section 1（対象プロバイダーリスト）、Section 2（固定スロット一覧表）、Section 3 ①（公式 Pricing URL）を更新します。
2. **README.md**: 概要文（社数・スロット数）および「スロット一覧」テーブルを更新します。

### ⑤ ビルド・品質検証・報告

1. `.venv/bin/python build.py` を実行して全成果物を再生成します。
2. `.venv/bin/python lint.py` を実行してエラーがないことを確認します。
3. ユーザーに変更内容を報告し、確認を待ちます（※自律コミットは禁止）。

---

## 6. コード・ドキュメント品質管理 (Lint プロトコル)

Python ソースコード (`.py`)、Markdown ファイル (`.md`)、およびマスターデータ (`data/slots.json`) を作成・編集した際は、**必ず完了報告前に lint を通してください**。

### ① Lint 一括実行

ルート直下で以下を実行します：

```bash
.venv/bin/python lint.py
```

* **Python**: `ruff` による構文・スタイル・フォーマット検証、および `Pylance` (`pyright`) による静的型チェック
* **Markdown**: `markdownlint-cli` による記法・空行・構造検証
* **データ整合性**: `src/common.py` の `validate_slots` および `validate_archive` による slots.json (27スロット) と archive.json の完全性・必須フィールド・非負価格の検証
* **ユニットテスト**: `pytest` によるコスト計算精度・フォーマット・バリデーション・更新退避動作の自動検証

### ② 自動修復

軽微なフォーマット崩れや行末空白などは `--fix` オプションで自動修復できます：

```bash
.venv/bin/python lint.py --fix
```

---

## 7. Git / Qiita 操作ポリシー

* **自律コミットの禁止**: AI エージェントは、勝手に `git commit` を実行してはなりません。
* **Qiita への反映（公開）の自律実行禁止**: Qiita 記事の更新（`src/update_qiita.py --apply` による公開記事への反映）は、必ずユーザーから明確な許可があった場合のみ実行してください。事前確認では `--apply` を付けず（デフォルト dry-run）に差分を提示します。
* **明確な指示が必須**: コミットおよび Qiita 記事の本番反映は、ユーザーから「コミットしてください」「Qiita を更新してください」等の**明確な指示・許可があった場合のみ**実行してください。
* 通常の作業や更新フローでは、ファイルの変更・生成・検証（Lint / Build）・Qiita 差分プレビューまでを行い、変更差分を報告してユーザーの確認・指示を待ちます。
