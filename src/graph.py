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
OUT_AGENT_PNG = ROOT_DIR / "dist" / "llm_cost_agent_by_price.png"

INPUT_COL = "$ / 1M input tokens"
CACHE_COL = "$ / 1M cache read tokens"
OUTPUT_COL = "$ / 1M output tokens"
AGENT_COST_COL = "Agent Task Cost ($)"

# コーディングエージェント標準シナリオ (案C: Anormaly社実測値準拠)
AGENT_INPUT_RATIO = 0.01  # 新規入力 (ミス 1.0% = 10,000 tokens / 1M)
AGENT_CACHE_RATIO = 0.99  # キャッシュ入力 (ヒット 99.0% = 990,000 tokens / 1M)
AGENT_OUTPUT_RATIO = 0.0035  # 出力 (対入力 0.35% = 3,500 tokens / 1M)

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
            "cache_read_cost_per_1m": CACHE_COL,
            "output_cost_per_1m": OUTPUT_COL,
            "reference_url": "Reference",
            "note": "Note",
        }
    )
    df["Model"] = df["Model"].astype(str).str.strip()
    df[INPUT_COL] = pd.to_numeric(df[INPUT_COL], errors="coerce")
    df[OUTPUT_COL] = pd.to_numeric(df[OUTPUT_COL], errors="coerce")

    # キャッシュ読み込み単価が存在しない場合は通常入力単価で補完
    if CACHE_COL not in df.columns:
        df[CACHE_COL] = df[INPUT_COL]
    else:
        cache_series = pd.Series(pd.to_numeric(df[CACHE_COL], errors="coerce"), index=df.index)
        df[CACHE_COL] = cache_series.fillna(df[INPUT_COL])

    df["Sum"] = df[INPUT_COL] + df[OUTPUT_COL]

    # エージェント実効コストの構成要素を算出
    df["cost_cache"] = df[CACHE_COL] * AGENT_CACHE_RATIO
    df["cost_miss"] = df[INPUT_COL] * AGENT_INPUT_RATIO
    df["cost_out"] = df[OUTPUT_COL] * AGENT_OUTPUT_RATIO
    df[AGENT_COST_COL] = df["cost_cache"] + df["cost_miss"] + df["cost_out"]

    df = df.dropna(subset=[INPUT_COL, OUTPUT_COL])

    if sort_by == "provider":
        prov_map = {p: i for i, p in enumerate(provider_order)}
        df["prov_order"] = df["Provider"].map(lambda p: prov_map.get(str(p), 999))
        df["orig_idx"] = df.index
        df = df.sort_values(by=["prov_order", "orig_idx"], ascending=[True, True])
        df = df.drop(columns=["prov_order", "orig_idx"]).reset_index(drop=True)
    elif sort_by == "agent":
        # コーディングエージェント実効コスト順
        df = df.sort_values(by=[AGENT_COST_COL, "Model"], ascending=[True, True])
        df = df.reset_index(drop=True)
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
        choices=["price", "provider", "agent", "both", "all"],
        default="all",
        help="Sort order: 'price', 'provider', 'agent', 'both' (price+prov), or 'all' (price+prov+agent, default)",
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


def build_agent_figure(df, date_str, xlim=None, legend_loc="upper right"):
    plot_df = df.copy()
    if xlim is not None:
        plot_df = plot_df[plot_df[AGENT_COST_COL] <= xlim].copy()

    labels = [f"{row['No.']}. {row['Model']}" for _, row in plot_df.iterrows()]
    cost_cache = plot_df["cost_cache"].values
    cost_miss = plot_df["cost_miss"].values
    cost_out = plot_df["cost_out"].values
    total_costs = plot_df[AGENT_COST_COL].values
    providers = plot_df["Provider"].values
    y_pos = np.arange(len(labels))

    present = [p for p in provider_order if p in set(providers)]
    extras = sorted({str(p) for p in providers if str(p) not in provider_order})
    present = present + extras
    prov_handles = [mpatches.Patch(color=provider_colors_aa.get(p, "#64748B"), label=p) for p in present]
    breakdown_handles = [
        mpatches.Patch(
            facecolor="#E2E8F0",
            edgecolor="#94A3B8",
            label="Cache Read (99% / 990k tokens)",
        ),
        mpatches.Patch(
            facecolor="#94A3B8",
            edgecolor="#64748B",
            label="Miss Input (1% / 10k tokens)",
        ),
        mpatches.Patch(
            facecolor="#475569",
            edgecolor="none",
            label="Output (0.35% / 3,500 tokens)",
        ),
    ]

    height = max(6.5, 0.38 * len(labels) + 2.0)
    fig, ax = plt.subplots(figsize=(13.5, height), dpi=300)

    max_val = float(np.max(total_costs)) if len(total_costs) > 0 else 1.0

    for i in range(len(plot_df)):
        c_cache = cost_cache[i]
        c_miss = cost_miss[i]
        c_out = cost_out[i]
        tot = total_costs[i]
        prov = providers[i]

        base = provider_colors_aa.get(str(prov), "#64748B")
        c_light = lighten_color(base, amount=0.65)
        c_mid = lighten_color(base, amount=0.30)

        # 1. キャッシュヒット入力 (99%)
        ax.barh(y_pos[i], c_cache, height=BAR_HEIGHT, color=c_light, edgecolor="none")
        # 2. キャッシュミス入力 (1%)
        ax.barh(y_pos[i], c_miss, left=c_cache, height=BAR_HEIGHT, color=c_mid, edgecolor="none")
        # 3. 出力 (0.35%)
        ax.barh(
            y_pos[i],
            c_out,
            left=c_cache + c_miss,
            height=BAR_HEIGHT,
            color=base,
            edgecolor="none",
        )

        # バー右側の金額ラベル
        ax.text(
            tot + (max_val * 0.012),
            y_pos[i],
            f"${tot:.4f}",
            va="center",
            ha="left",
            fontsize=8.5,
            color="#334155",
            fontweight="semibold",
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=10)
    ax.invert_yaxis()

    if xlim:
        ax.set_xlim(0, xlim)
    else:
        ax.set_xlim(0, max_val * 1.15)

    title_text = (
        f"Coding Agent Task Cost Comparison ({date_str})\n"
        r"$\bf{Scenario:}$ 1M Normalized Input (99% Cache Hit, 1% Miss) + 3,500 Output Tokens"
    )
    ax.set_title(
        title_text,
        fontsize=13,
        fontweight="bold",
        pad=15,
        loc="center",
    )
    ax.set_xlabel("Effective Cost ($) per 1M Input Tokens Task", fontsize=11, labelpad=8)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    # 凡例の配置 (右上)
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
        handles=breakdown_handles,
        title="Cost Breakdown",
        loc="upper right",
        bbox_to_anchor=(0.98, 0.68),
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

    if args.order in ("all", "both", "price"):
        # 1. 価格順 (dist/llm_cost_by_price.png)
        df_price, date_str = load_data(slots_path, args.date, sort_by="price")
        out_price = Path(args.out) if (args.out and args.order == "price") else OUT_PRICE_PNG
        fig_price = build_figure(df_price, date_str, xlim=args.xlim, title_suffix="by Price", legend_loc=price_legend)
        out_price.parent.mkdir(parents=True, exist_ok=True)
        fig_price.savefig(out_price, dpi=300, bbox_inches="tight")
        plt.close(fig_price)
        print(f"saved (by price): {out_price}")

    if args.order in ("all", "both", "provider"):
        # 2. プロバイダー順 (dist/llm_cost_by_provider.png)
        df_prov, date_str = load_data(slots_path, args.date, sort_by="provider")
        out_prov = Path(args.out) if (args.out and args.order == "provider") else OUT_PROVIDER_PNG
        fig_prov = build_figure(df_prov, date_str, xlim=args.xlim, title_suffix="by Provider", legend_loc=prov_legend)
        out_prov.parent.mkdir(parents=True, exist_ok=True)
        fig_prov.savefig(out_prov, dpi=300, bbox_inches="tight")
        plt.close(fig_prov)
        print(f"saved (by provider): {out_prov}")

    if args.order in ("all", "agent"):
        # 3. エージェント実効コスト順 (dist/llm_cost_agent_by_price.png)
        df_agent, date_str = load_data(slots_path, args.date, sort_by="agent")
        out_agent = Path(args.out) if (args.out and args.order == "agent") else OUT_AGENT_PNG
        fig_agent = build_agent_figure(df_agent, date_str, xlim=args.xlim)
        out_agent.parent.mkdir(parents=True, exist_ok=True)
        fig_agent.savefig(out_agent, dpi=300, bbox_inches="tight")
        plt.close(fig_agent)
        print(f"saved (coding agent): {out_agent}")


if __name__ == "__main__":
    main()
