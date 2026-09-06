"""LLM API コスト比較グラフ生成スクリプト (data/slots.json -> dist/llm_cost_by_price.png & dist/llm_cost_by_provider.png)."""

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
OUT_PRICE_PNG = ROOT_DIR / "dist" / "llm_cost_by_price.png"
OUT_PNG = OUT_PRICE_PNG  # 後方互換性
OUT_PROVIDER_PNG = ROOT_DIR / "dist" / "llm_cost_by_provider.png"
INPUT_COL = "$ / 1M input tokens"
OUTPUT_COL = "$ / 1M output tokens"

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


def load_data(slots_path: Path, date_override: str | None = None, sort_by: str = "price"):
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

    if sort_by == "provider":
        prov_map = {p: i for i, p in enumerate(provider_order)}
        df["prov_order"] = df["Provider"].map(lambda p: prov_map.get(str(p), 999))
        df["orig_idx"] = df.index
        df = df.sort_values(by=["prov_order", "orig_idx"], ascending=[True, True])
        df = df.drop(columns=["prov_order", "orig_idx"]).reset_index(drop=True)
    else:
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
    p.add_argument("--out", default=None, help="Output PNG path (default: dist/llm_cost.png)")
    p.add_argument(
        "--order",
        choices=["price", "provider", "both"],
        default="both",
        help="Sort order: 'price' (ascending), 'provider' (by provider & model), or 'both' (default: both)",
    )
    p.add_argument(
        "--legend-loc",
        choices=["auto", "upper right", "lower right"],
        default="auto",
        help="Legend placement: 'auto' (upper right for price, lower right for provider), or explicit location",
    )
    return p.parse_args()


# Matplotlib 設定
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BAR_HEIGHT = 0.68


def lighten_color(color, amount=0.45):
    c = mcolors.to_rgb(color)
    return tuple((1 - amount) * x + amount * 1.0 for x in c)


def build_figure(df, date_str, xlim=None, title_suffix="", legend_loc="upper right"):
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
    extras = sorted({str(p) for p in providers if str(p) not in provider_order})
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
            label="Output tokens (Provider color)",
        ),
    ]

    # 行数に応じて高さを自動調整 (行あたり0.38インチ + 余白)
    height = max(6.5, 0.38 * len(labels) + 2.0)
    fig, ax = plt.subplots(figsize=(13, height), dpi=300)
    for i, (inp, out, prov) in enumerate(zip(input_cost, output_cost, providers)):
        base = provider_colors_aa.get(str(prov), "#64748B")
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
    title_text = f"LLM API Cost Comparison {title_suffix} ({date_str})".replace("  ", " ").strip()
    ax.set_title(
        title_text,
        fontsize=14,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("USD ($) per 1M tokens", fontsize=11, labelpad=8)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    # 凡例の配置
    if legend_loc == "lower right":
        leg1 = ax.legend(
            handles=prov_handles,
            title="Provider",
            loc="lower right",
            bbox_to_anchor=(0.98, 0.17),
            ncol=2,
            frameon=True,
            fontsize=9,
            title_fontsize=10,
        )
        ax.add_artist(leg1)
        ax.legend(
            handles=token_handles,
            title="Token Type",
            loc="lower right",
            bbox_to_anchor=(0.98, 0.03),
            ncol=1,
            frameon=True,
            fontsize=9,
            title_fontsize=10,
        )
    else:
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
    slots_path = Path(args.slots)
    prov_legend = args.legend_loc if args.legend_loc != "auto" else "lower right"
    price_legend = args.legend_loc if args.legend_loc != "auto" else "upper right"

    if args.order == "both":
        # 1. 価格順 (dist/llm_cost_by_price.png)
        df_price, date_str = load_data(slots_path, args.date, sort_by="price")
        out_price = Path(args.out) if args.out else OUT_PRICE_PNG
        fig_price = build_figure(df_price, date_str, xlim=args.xlim, title_suffix="by Price", legend_loc=price_legend)
        out_price.parent.mkdir(parents=True, exist_ok=True)
        fig_price.savefig(out_price, dpi=300, bbox_inches="tight")
        plt.close(fig_price)
        print(f"saved (by price): {out_price}")

        # 2. プロバイダー順 (dist/llm_cost_by_provider.png)
        df_prov, _ = load_data(slots_path, args.date, sort_by="provider")
        out_prov = OUT_PROVIDER_PNG
        fig_prov = build_figure(df_prov, date_str, xlim=args.xlim, title_suffix="by Provider", legend_loc=prov_legend)
        fig_prov.savefig(out_prov, dpi=300, bbox_inches="tight")
        plt.close(fig_prov)
        print(f"saved (by provider): {out_prov}")
    elif args.order == "provider":
        df_prov, date_str = load_data(slots_path, args.date, sort_by="provider")
        out_prov = Path(args.out) if args.out else OUT_PROVIDER_PNG
        fig_prov = build_figure(df_prov, date_str, xlim=args.xlim, title_suffix="by Provider", legend_loc=prov_legend)
        out_prov.parent.mkdir(parents=True, exist_ok=True)
        fig_prov.savefig(out_prov, dpi=300, bbox_inches="tight")
        plt.close(fig_prov)
        print(f"saved (by provider): {out_prov}")
    else:  # price
        df_price, date_str = load_data(slots_path, args.date, sort_by="price")
        out_price = Path(args.out) if args.out else OUT_PRICE_PNG
        fig_price = build_figure(df_price, date_str, xlim=args.xlim, title_suffix="by Price", legend_loc=price_legend)
        out_price.parent.mkdir(parents=True, exist_ok=True)
        fig_price.savefig(out_price, dpi=300, bbox_inches="tight")
        plt.close(fig_price)
        print(f"saved (by price): {out_price}")


if __name__ == "__main__":
    main()
