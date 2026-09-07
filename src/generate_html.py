"""LLM API コスト HTML ダッシュボード生成スクリプト (data/slots.json -> dist/index.html)."""

import argparse
import datetime
import json
from pathlib import Path

from common import (
    DIST_DIR,
    PROVIDER_ORDER,
    SLOTS_PATH,
    TEMPLATE_HTML_PATH,
    enrich_slot,
    load_slots_raw,
)

OUT_HTML = DIST_DIR / "index.html"


def generate_html(slots_data: list, date_str: str, template_path: Path | None = None) -> str:
    """スロットデータからインタラクティブHTMLダッシュボードを生成."""
    enriched = []
    for s in slots_data:
        # 既に enrich 済みの場合はそのまま、生データの場合は enrich_slot を適用
        if "color" in s and "agent_cost" in s:
            enriched.append(dict(s))
        else:
            enriched.append(enrich_slot(s))

    # エージェント実効コスト順で初期化
    enriched.sort(key=lambda x: (x["agent_cost"], x["model"]))
    for i, item in enumerate(enriched, 1):
        item["default_rank"] = i

    json_payload = json.dumps(enriched, ensure_ascii=False)
    providers_json = json.dumps(PROVIDER_ORDER, ensure_ascii=False)

    tpl_path = template_path or TEMPLATE_HTML_PATH
    template = tpl_path.read_text(encoding="utf-8")

    return (
        template.replace("{{DATE_STR}}", date_str)
        .replace("{{JSON_PAYLOAD}}", json_payload)
        .replace("{{PROVIDERS_JSON}}", providers_json)
    )


def main():
    parser = argparse.ArgumentParser(description="Generate HTML dashboard from slots.json")
    parser.add_argument("--slots", default=str(SLOTS_PATH), help="Path to slots.json")
    parser.add_argument("--template", default=str(TEMPLATE_HTML_PATH), help="Path to index.html template")
    parser.add_argument("--out", default=str(OUT_HTML), help="Path to output index.html")
    args = parser.parse_args()

    slots_list = load_slots_raw(Path(args.slots))
    date_str = datetime.date.today().isoformat()

    html_str = generate_html(slots_list, date_str, template_path=Path(args.template))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_str, encoding="utf-8")
    print(f"saved HTML: {out_path}")


if __name__ == "__main__":
    main()
