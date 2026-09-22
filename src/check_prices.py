"""スロット一覧および各社公式Pricing URL確認スクリプト (data/slots.json)."""

from common import EXPECTED_SLOT_COUNT, SLOTS_PATH, load_slots_raw


def main():
    slots = load_slots_raw(SLOTS_PATH)
    if not slots:
        print(f"Error: No slots found in {SLOTS_PATH}")
        return

    print("\n" + "=" * 105)
    print(f"  LLM API 固定 {EXPECTED_SLOT_COUNT} スロット一覧 & 公式 Reference URL ({len(slots)} slots)")
    print("=" * 105)
    print(
        f"{'No':<3} | {'Provider':<12} | {'Slot':<12} | {'Model':<25} | "
        f"{'Input':<7} | {'Cache':<8} | {'Output':<7} | {'Total':<7} | {'Reference URL'}"
    )
    print("-" * 105)

    for i, s in enumerate(slots, 1):
        inp = float(s.get("input_cost_per_1m", 0.0))
        cache_val = s.get("cache_read_cost_per_1m")
        cache_str = f"${float(cache_val):<7.4f}" if cache_val is not None else "-"
        out = float(s.get("output_cost_per_1m", 0.0))
        tot = inp + out
        print(
            f"{i:<3} | {s['provider']:<12} | {s['slot']:<12} | {s['model']:<25} | "
            f"${inp:<6.2f} | {cache_str:<8} | ${out:<6.2f} | ${tot:<6.2f} | {s.get('reference_url', '-')}"
        )

    print("-" * 105)
    print("※ 調査プロトコルと更新ルールは AGENTS.md を参照してください。")
    print("※ 価格更新後は `.venv/bin/python build.py` を実行して成果物を再生成します。\n")


if __name__ == "__main__":
    main()
