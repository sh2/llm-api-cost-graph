"""LLM API コスト比較グラフ生成スクリプト (data/slots.json -> dist/llm_cost.png)."""

import argparse
import json
from datetime import date
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
SLOTS_PATH = ROOT_DIR / "data" / "slots.json"
OUT_PNG = ROOT_DIR / "dist" / "llm_cost.png"
INPUT_COL = "$ / 1M input tokens"
OUTPUT_COL = "$ / 1M output tokens"


def load_data(slots_path: Path, date_override: str | None = None):
    with open(slots_path, encoding="utf-8") as f:
        data = json.load(f)

    slots_list = data["slots"] if isinstance(data, dict) and "slots" in data else data
    df = pd.DataFrame(slots_list)
    df = df.rename(
        columns={
            "provider": "Provider",
            "slot": "Slot",
            "model": "Model",
            "input_cost_per_1m": INPUT_COL,
            "output_cost_per_1m": OUTPUT_COL,
            "reference_url": "Reference",
            "note": "Note",
        }
    )
    df["Model"] = df["Model"].astype(str).str.strip()
    df[INPUT_COL] = pd.to_numeric(df[INPUT_COL], errors="coerce")
    df[OUTPUT_COL] = pd.to_numeric(df[OUTPUT_COL], errors="coerce")
    df["Sum"] = df[INPUT_COL] + df[OUTPUT_COL]
    df = df.dropna(subset=[INPUT_COL, OUTPUT_COL])

    # 安い順にソート (同額はModel名で安定化)
    df = df.sort_values(by=["Sum", "Model"], ascending=[True, True])
    df = df.reset_index(drop=True)
    df["No."] = np.arange(1, len(df) + 1)

    if date_override:
        date_str = date_override
    else:
        date_str = date.today().isoformat()
    return df, date_str


def parse_args():
    p = argparse.ArgumentParser(description="LLM API cost graph from slots.json")
    p.add_argument("--slots", default=str(SLOTS_PATH), help="Path to slots.json")
    p.add_argument("--date", default=None, help="YYYY-MM-DD (default: today)")
    p.add_argument("--xlim", type=float, default=None, help="Optional max x-axis limit")
    p.add_argument("--out", default=str(OUT_PNG), help="Output PNG path (default: dist/llm_cost.png)")
    return p.parse_args()


# Matplotlib 設定
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

provider_colors_aa = {
    "Anthropic": "#CC785C",
    "OpenAI": "#1F1F1F",
    "Google": "#33A853",
    "xAI": "#7068D3",
    "Moonshot AI": "#047AFE",
    "Alibaba": "#FF7019",
    "Meta": "#0088F4",
    "DeepSeek": "#2243E3",
    "Z.ai": "#2A82EF",
}

provider_order = [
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

BAR_HEIGHT = 0.68


def lighten_color(color, amount=0.45):
    c = mcolors.to_rgb(color)
    return tuple((1 - amount) * x + amount * 1.0 for x in c)


def build_figure(df, date_str, xlim=None, title_suffix=""):
    if xlim is not None:
        plot_df = df[df["Sum"] <= xlim].copy()
    else:
        plot_df = df.copy()

    labels = [f"{row['No.']}. {row['Model']}" for _, row in plot_df.iterrows()]
    input_cost = plot_df[INPUT_COL].values
    output_cost = plot_df[OUTPUT_COL].values
    providers = plot_df["Provider"].values
    y_pos = np.arange(len(labels))

    present = [p for p in provider_order if p in set(providers)]
    extras = sorted({p for p in providers if p not in provider_order})
    present = present + extras
    prov_handles = [mpatches.Patch(color=provider_colors_aa.get(p, "#64748B"), label=p) for p in present]
    token_handles = [
        mpatches.Patch(
            facecolor="#D1D5DB",
            edgecolor="#9CA3AF",
            label="Input tokens (Light shade)",
        ),
        mpatches.Patch(
            facecolor="#4B5563",
            edgecolor="none",
            label="Output tokens (Solid shade)",
        ),
    ]

    # 行数に応じて高さを自動調整 (行あたり0.38インチ + 余白)
    height = max(6.5, 0.38 * len(labels) + 2.0)
    fig, ax = plt.subplots(figsize=(13, height), dpi=300)
    for i, (inp, out, prov) in enumerate(zip(input_cost, output_cost, providers)):
        base = provider_colors_aa.get(prov, "#64748B")
        light = lighten_color(base, amount=0.45)
        ax.barh(y_pos[i], inp, height=BAR_HEIGHT, color=light, edgecolor="none")
        ax.barh(
            y_pos[i],
            out,
            left=inp,
            height=BAR_HEIGHT,
            color=base,
            edgecolor="none",
        )
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=10)
    ax.invert_yaxis()
    if xlim:
        ax.set_xlim(0, xlim)
    ax.set_title(
        f"LLM API Cost Comparison ({date_str}{title_suffix})",
        fontsize=14,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("USD ($) per 1M tokens", fontsize=11, labelpad=8)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    # 凡例 (右上)
    leg1 = ax.legend(
        handles=prov_handles,
        title="Provider",
        loc="upper right",
        bbox_to_anchor=(0.98, 0.98),
        ncol=2,
        frameon=True,
        fontsize=9,
        title_fontsize=10,
    )
    ax.add_artist(leg1)
    ax.legend(
        handles=token_handles,
        title="Token Type",
        loc="upper right",
        bbox_to_anchor=(0.98, 0.74),
        ncol=1,
        frameon=True,
        fontsize=9,
        title_fontsize=10,
    )
    fig.tight_layout()
    return fig


def main():
    args = parse_args()
    df, date_str = load_data(Path(args.slots), args.date)
    print(f"models: {len(df)}  date: {date_str}  source: {args.slots}")

    fig = build_figure(df, date_str, xlim=args.xlim)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"saved: {out_path}")


if __name__ == "__main__":
    main()
