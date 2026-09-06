"""Qiita貼り付け用 Markdown 価格表生成スクリプト (data/slots.json -> dist/table.md)."""

import argparse
import datetime
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SLOTS_PATH = ROOT_DIR / "data" / "slots.json"
OUT_TABLE = ROOT_DIR / "dist" / "table.md"

PROVIDER_ORDER = [
    "OpenAI",
    "Anthropic",
    "Google",
    "xAI",
    "Meta",
    "Moonshot AI",
    "Z.ai",
    "Alibaba",
    "DeepSeek",
]


def fmt_usd(val: float) -> str:
    """USD金額を適切な桁数で整形 ($0.10, $0.435, $10.00 など)."""
    s = f"{val:.4f}".rstrip("0").rstrip(".")
    # 小数第2位までは最低限表示
    parts = s.split(".")
    if len(parts) == 1:
        return f"${parts[0]}.00"
    elif len(parts[1]) == 1:
        return f"${parts[0]}.{parts[1]}0"
    return f"${s}"


def generate_markdown_tables(slots_data: list, date_str: str) -> str:
    items = []
    for s in slots_data:
        inp = float(s.get("input_cost_per_1m", 0.0))
        cache_val = s.get("cache_read_cost_per_1m")
        cache = float(cache_val) if cache_val is not None else inp
        out = float(s.get("output_cost_per_1m", 0.0))
        tot = round(inp + out, 4)
        agent_cost = round(0.99 * cache + 0.01 * inp + 0.0035 * out, 4)
        items.append(
            {
                "provider": s.get("provider", ""),
                "slot": s.get("slot", ""),
                "model": s.get("model", ""),
                "input": inp,
                "cache": cache,
                "output": out,
                "total": tot,
                "agent_cost": agent_cost,
                "url": s.get("reference_url", ""),
                "note": s.get("note", ""),
            }
        )

    # --- 1. プロバイダー＆モデル順の表 ---
    def prov_sort_key(x):
        prov = x["provider"]
        idx = PROVIDER_ORDER.index(prov) if prov in PROVIDER_ORDER else 999
        return idx

    by_provider = sorted(items, key=prov_sort_key)

    t1_lines = [
        "### 1. Price List by Provider & Model",
        "",
        "| No | Provider | Model | 1M Input | 1M Output |",
        "| :-: | :--- | :--- | -: | -: |",
    ]
    t1_notes: list[str] = []
    for i, it in enumerate(by_provider, 1):
        note_str = it["note"].strip()
        if note_str:
            t1_notes.append(note_str)
            mark = f" ※{len(t1_notes)}"
        else:
            mark = ""
        t1_lines.append(
            f"| {i} | **{it['provider']}** | {it['model']}{mark} | {fmt_usd(it['input'])} | {fmt_usd(it['output'])} |"
        )

    if t1_notes:
        t1_lines.append("")
        for idx, n in enumerate(t1_notes, 1):
            t1_lines.append(f"* ※{idx}: {n}")

    # --- 2. 標準価格が安い順（昇順）の表 ---
    by_price = sorted(items, key=lambda x: (x["total"], x["model"]))

    t2_lines = [
        "### 2. Standard Price Ranking (Ascending Order by Input + Output)",
        "",
        "| Rank | Model | 1M Input | 1M Output | Total (1M In+Out) |",
        "| :-: | :--- | -: | -: | -: |",
    ]
    t2_notes: list[str] = []
    for i, it in enumerate(by_price, 1):
        note_str = it["note"].strip()
        if note_str:
            t2_notes.append(note_str)
            mark = f" ※{len(t2_notes)}"
        else:
            mark = ""
        t2_lines.append(
            f"| {i} | **{it['model']}**{mark} | {fmt_usd(it['input'])} | {fmt_usd(it['output'])} | {fmt_usd(it['total'])} |"
        )

    if t2_notes:
        t2_lines.append("")
        for idx, n in enumerate(t2_notes, 1):
            t2_lines.append(f"* ※{idx}: {n}")

    # --- 3. コーディングエージェント実効コスト順（昇順）の表 ---
    by_agent = sorted(items, key=lambda x: (x["agent_cost"], x["model"]))

    t3_lines = [
        "### 3. Coding Agent Task Cost Ranking (Ascending Order)",
        "",
        "> **シナリオ基準:** 入力 1M tokens (キャッシュヒット 99.0% / 新規入力 1.0%) ＋ 出力 3,500 tokens (対入力 0.35%)",
        "> 計算式: $\\text{Agent Cost} = 0.99 \\times P_{\\text{cache}} + 0.01 \\times P_{\\text{input}} + 0.0035 \\times P_{\\text{output}}$",
        "",
        "| Rank | Model | 1M Cache | 1M Input | 1M Output | Agent Task Cost |",
        "| :-: | :--- | -: | -: | -: | -: |",
    ]
    t3_notes: list[str] = []
    for i, it in enumerate(by_agent, 1):
        note_str = it["note"].strip()
        if note_str:
            t3_notes.append(note_str)
            mark = f" ※{len(t3_notes)}"
        else:
            mark = ""
        t3_lines.append(
            f"| {i} | **{it['model']}**{mark} | {fmt_usd(it['cache'])} | {fmt_usd(it['input'])} | {fmt_usd(it['output'])} | **{fmt_usd(it['agent_cost'])}** |"
        )

    if t3_notes:
        t3_lines.append("")
        for idx, n in enumerate(t3_notes, 1):
            t3_lines.append(f"* ※{idx}: {n}")

    content = f"""<!--
  LLM API Cost Comparison Markdown Tables
  Generated: {date_str}
  Master data: data/slots.json ({len(PROVIDER_ORDER)} providers, {len(slots_data)} slots)
-->

## 📊 LLM API Cost Comparison Tables (As of {date_str})

{chr(10).join(t1_lines)}

---

{chr(10).join(t2_lines)}

---

{chr(10).join(t3_lines)}
"""
    return content


def main():
    parser = argparse.ArgumentParser(description="Generate Qiita markdown tables from slots.json")
    parser.add_argument("--slots", default=str(SLOTS_PATH), help="Path to slots.json")
    parser.add_argument("--out", default=str(OUT_TABLE), help="Path to output table.md")
    args = parser.parse_args()

    with open(args.slots, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict) and "slots" in data and isinstance(data["slots"], list):
        slots_list = data["slots"]
    elif isinstance(data, list):
        slots_list = data
    else:
        slots_list = []

    date_str = datetime.date.today().isoformat()

    md_content = generate_markdown_tables(slots_list, date_str)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md_content, encoding="utf-8")
    print(f"saved Markdown table: {out_path}")


if __name__ == "__main__":
    main()
