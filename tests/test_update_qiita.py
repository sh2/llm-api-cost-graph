"""src/update_qiita.py のユニットテスト."""

from pathlib import Path

import pytest

from update_qiita import (
    build_updated_article,
    load_env_token,
    prepend_history,
    update_title,
)

SAMPLE_BODY = """OpenAI GPT、Anthropic Claude のAPIコストまとめです。

- 2026-12-22 変更A
- 2026-12-20 変更B
- 2026-12-12 変更C

<details>
<summary>過去の更新履歴</summary>

- 2026-12-11 変更D
</details>

---

### 1. Price List by Provider & Model

![llm_cost_by_provider.png](https://qiita-image-store.s3.ap-northeast-1.amazonaws.com/old-1.png)

| No | Provider | Model | 1M Input | 1M Output |
| :-: | :--- | :--- | -: | -: |
| 1 | **OpenAI** | Old Model | $1.00 | $2.00 |

---

### 2. Standard Price Ranking (Ascending Order by Input + Output)

![llm_cost_by_price.png](https://qiita-image-store.s3.ap-northeast-1.amazonaws.com/old-2.png)

| Rank | Model | 1M Input | 1M Output | Total (1M In+Out) |
| :-: | :--- | -: | -: | -: |
| 1 | **Old Model** | $1.00 | $2.00 | $3.00 |

---

### 3. Coding Agent Task Cost Ranking (Ascending Order)

![llm_cost_agent_by_price.png](https://qiita-image-store.s3.ap-northeast-1.amazonaws.com/old-3.png)

| Rank | Model | 1M Cache | 1M Input | 1M Output | Agent Cost (100M) |
| :-: | :--- | -: | -: | -: | -: |
| 1 | **Old Model** | $0.10 | $1.00 | $2.00 | **$11.60** |

---

### 4. Reference

https://openai.com/api/pricing/
"""

SAMPLE_TABLE_MD = """## 📊 LLM API Cost Comparison Tables (As of 2026-12-26)

### 1. Price List by Provider & Model

| No | Provider | Model | 1M Input | 1M Output |
| :-: | :--- | :--- | -: | -: |
| 1 | **OpenAI** | New Model | $0.50 | $1.00 |

---

### 2. Standard Price Ranking (Ascending Order by Input + Output)

| Rank | Model | 1M Input | 1M Output | Total (1M In+Out) |
| :-: | :--- | -: | -: | -: |
| 1 | **New Model** | $0.50 | $1.00 | $1.50 |

---

### 3. Coding Agent Task Cost Ranking (Ascending Order)

| Rank | Model | 1M Cache | 1M Input | 1M Output | Agent Cost (100M) |
| :-: | :--- | -: | -: | -: | -: |
| 1 | **New Model** | $0.05 | $0.50 | $1.00 | **$5.80** |
"""


def test_update_title_replaces_existing_date() -> None:
    assert (
        update_title("LLM APIコストまとめ（2026-12-22更新）", "2026-12-26") == "LLM APIコストまとめ（2026-12-26更新）"
    )


def test_update_title_appends_when_missing() -> None:
    assert update_title("LLM APIコストまとめ", "2026-12-26") == "LLM APIコストまとめ（2026-12-26更新）"


def test_prepend_history_rotates_to_details() -> None:
    updated = prepend_history(SAMPLE_BODY, "2026-12-26", "New Modelを追加")
    assert "- 2026-12-26 New Modelを追加\n- 2026-12-22 変更A\n- 2026-12-20 変更B" in updated
    assert "<summary>過去の更新履歴</summary>\n\n- 2026-12-12 変更C\n- 2026-12-11 変更D\n</details>" in updated


def test_prepend_history_avoids_duplicate() -> None:
    updated = prepend_history(SAMPLE_BODY, "2026-12-22", "変更A")
    assert updated == SAMPLE_BODY


def test_build_updated_article_preserves_images() -> None:
    title, body = build_updated_article(
        current_title="LLM APIコストまとめ（2026-12-22更新）",
        current_body=SAMPLE_BODY,
        table_md=SAMPLE_TABLE_MD,
        update_date="2026-12-26",
        summary="New Modelを追加",
    )
    assert title == "LLM APIコストまとめ（2026-12-26更新）"
    assert "![llm_cost_by_provider.png](https://qiita-image-store.s3.ap-northeast-1.amazonaws.com/old-1.png)" in body
    assert "![llm_cost_by_price.png](https://qiita-image-store.s3.ap-northeast-1.amazonaws.com/old-2.png)" in body
    assert "![llm_cost_agent_by_price.png](https://qiita-image-store.s3.ap-northeast-1.amazonaws.com/old-3.png)" in body
    assert "New Model" in body
    assert "Old Model" not in body
    assert "### 4. Reference" in body


def test_build_updated_article_replaces_images_with_base_url() -> None:
    _, body = build_updated_article(
        current_title="LLM APIコストまとめ（2026-12-22更新）",
        current_body=SAMPLE_BODY,
        table_md=SAMPLE_TABLE_MD,
        update_date="2026-12-26",
        image_base_url="https://raw.githubusercontent.com/example/repo/main/dist/",
    )
    assert (
        "![llm_cost_by_provider.png](https://raw.githubusercontent.com/example/repo/main/dist/llm_cost_by_provider.png?v=2026-12-26)"
        in body
    )


def test_load_env_token_reads_dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QIITA_TOKEN", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text('# comment\nQIITA_TOKEN="test-token-123"\n', encoding="utf-8")
    assert load_env_token(env_file) == "test-token-123"
