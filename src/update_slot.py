"""スロット情報更新 & 旧モデル自動アーカイブスクリプト.

data/slots.json の指定スロットを新モデル情報に更新し、
旧モデル情報を data/archive.json に日付付きで自動退避します。
"""

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any

from common import ARCHIVE_PATH, SLOTS_PATH, validate_slots


def parse_args():
    parser = argparse.ArgumentParser(description="Update a slot and archive the old model information.")
    parser.add_argument("--provider", required=True, help="Provider name (e.g., Google, OpenAI, Anthropic)")
    parser.add_argument("--slot", required=True, help="Slot name (e.g., Flash, Astra, Pro, Haiku)")
    parser.add_argument("--model", required=True, help="New model name (e.g., Gemini 3.9 Flash)")
    parser.add_argument("--input", required=True, type=float, help="Input cost per 1M tokens ($)")
    parser.add_argument(
        "--cache-read",
        default=None,
        type=float,
        help="Cache read cost per 1M tokens ($) (default: inherit previous value unless --no-cache is set)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Explicitly set cache read cost to None (no cache discount supported)",
    )
    parser.add_argument("--output", required=True, type=float, help="Output cost per 1M tokens ($)")
    parser.add_argument("--ref", default=None, help="Reference URL (default: keep existing reference URL)")
    parser.add_argument("--note", default="", help="Note for the slot (e.g., Promo rate through 2026-12)")
    return parser.parse_args()


def load_json(path: Path) -> Any:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Any):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main():
    args = parse_args()

    # 1. slots.json の読み込み
    slots_data = load_json(SLOTS_PATH)
    if not isinstance(slots_data, dict) or "slots" not in slots_data or not isinstance(slots_data["slots"], list):
        print(f"Error: Invalid format in {SLOTS_PATH}")
        sys.exit(1)

    slots: list[dict[str, Any]] = slots_data["slots"]

    # 2. 該当スロットの検索 (大文字小文字を許容して照合)
    target_idx = None
    for i, s in enumerate(slots):
        if (
            str(s.get("provider", "")).strip().lower() == args.provider.strip().lower()
            and str(s.get("slot", "")).strip().lower() == args.slot.strip().lower()
        ):
            target_idx = i
            break

    if target_idx is None:
        print(f"Error: Slot not found for Provider='{args.provider}', Slot='{args.slot}'.")
        print("Available slots:")
        for s in slots:
            print(f"  - {s.get('provider')}: {s.get('slot')} ({s.get('model')})")
        sys.exit(1)

    old_slot = slots[target_idx]
    today_str = datetime.date.today().isoformat()

    # 3. 新スロット情報の構築 & キャッシュ読み込み単価の決定
    if args.no_cache:
        cache_read = None
    elif args.cache_read is not None:
        cache_read = float(args.cache_read)
    else:
        cache_read = old_slot.get("cache_read_cost_per_1m")
        if cache_read is not None:
            print(f"ℹ️ Notice: --cache-read not specified. Inherited previous value: ${cache_read:.4f}")

    ref_url = args.ref if args.ref is not None else old_slot.get("reference_url", "")
    new_slot = {
        "provider": old_slot.get("provider"),  # 正式なプロバイダ表記を維持
        "slot": old_slot.get("slot"),  # 正式なスロット表記を維持
        "model": args.model.strip(),
        "input_cost_per_1m": float(args.input),
        "cache_read_cost_per_1m": cache_read,
        "output_cost_per_1m": float(args.output),
        "reference_url": ref_url,
        "note": args.note.strip(),
    }

    # 4. バリデーションチェック (保存前セーフティネット)
    test_slots = list(slots)
    test_slots[target_idx] = new_slot
    valid, errors = validate_slots(test_slots)
    if not valid:
        print("\n✗ Validation Error: Update aborted due to invalid slot configuration:")
        for err in errors:
            print(f"    - {err}")
        sys.exit(1)

    # 5. 旧モデル情報を archive.json に退避
    archive_data = load_json(ARCHIVE_PATH)
    if not isinstance(archive_data, list):
        archive_data = []

    archived_entry = {
        "provider": old_slot.get("provider"),
        "slot": old_slot.get("slot"),
        "model": old_slot.get("model"),
        "input_cost_per_1m": old_slot.get("input_cost_per_1m"),
        "cache_read_cost_per_1m": old_slot.get("cache_read_cost_per_1m"),
        "output_cost_per_1m": old_slot.get("output_cost_per_1m"),
        "reference_url": old_slot.get("reference_url"),
        "note": old_slot.get("note", ""),
        "archived_date": today_str,
    }
    archive_data.insert(0, archived_entry)
    save_json(ARCHIVE_PATH, archive_data)
    print(f"✓ Archived old model to {ARCHIVE_PATH}:")
    print(f"    {old_slot.get('provider')} / {old_slot.get('slot')}: {old_slot.get('model')} (Archived on {today_str})")

    # 6. slots.json の保存
    slots[target_idx] = new_slot
    save_json(SLOTS_PATH, slots_data)
    print(f"✓ Updated slot in {SLOTS_PATH}:")
    print(f"    Model: {new_slot['model']}")
    print(f"    Input: ${new_slot['input_cost_per_1m']:.4f} / 1M tokens")
    if new_slot["cache_read_cost_per_1m"] is not None:
        print(f"    Cache Read: ${new_slot['cache_read_cost_per_1m']:.4f} / 1M tokens")
    else:
        print("    Cache Read: None (No cache discount)")
    print(f"    Output: ${new_slot['output_cost_per_1m']:.4f} / 1M tokens")
    print(f"    Reference: {new_slot['reference_url']}")
    if new_slot["note"]:
        print(f"    Note: {new_slot['note']}")

    print("\nNext steps to finalize:")
    print("1. Update README.md and AGENTS.md slot tables if needed.")
    print("2. Run `.venv/bin/python build.py` to regenerate dist/ artifacts.")
    print("3. Run `.venv/bin/python lint.py` to ensure code and docs quality.")
    print('4. Optionally preview Qiita diff with `.venv/bin/python src/update_qiita.py --summary "<summary>"`.')


if __name__ == "__main__":
    main()
