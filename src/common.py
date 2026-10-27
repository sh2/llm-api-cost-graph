"""LLM API コスト比較プロジェクト 共通定数・計算ロジック・データローダーモジュール."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SLOTS_PATH = DATA_DIR / "slots.json"
ARCHIVE_PATH = DATA_DIR / "archive.json"
DIST_DIR = ROOT_DIR / "dist"
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
TEMPLATE_HTML_PATH = TEMPLATES_DIR / "index.html"

# Artificial Analysis (https://artificialanalysis.ai/) 準拠のブランドカラー
PROVIDER_COLORS: dict[str, str] = {
    "Anthropic": "#CC785C",
    "OpenAI": "#1F1F1F",
    "Google": "#33A853",
    "xAI": "#7068D3",
    "Moonshot AI": "#047AFE",
    "Alibaba": "#FF7019",
    "Meta": "#0088F4",
    "DeepSeek": "#2243E3",
    "Z.ai": "#2A82EF",
    "Xiaomi": "#FF6900",
}

# 10社プロバイダー標準表示順
PROVIDER_ORDER: list[str] = [
    "OpenAI",
    "Anthropic",
    "Google",
    "xAI",
    "Meta",
    "Moonshot AI",
    "Z.ai",
    "Alibaba",
    "DeepSeek",
    "Xiaomi",
]

# コーディングエージェント標準シナリオパラメータ (100M Input 規模: 積極利用1日分 / 通常利用2〜3日分相当)
AGENT_INPUT_RATIO: float = 1.0  # 新規入力 (ミス 1.0% = 1M tokens / 100M)
AGENT_CACHE_RATIO: float = 99.0  # キャッシュ入力 (ヒット 99.0% = 99M tokens / 100M)
AGENT_OUTPUT_RATIO: float = 0.35  # 出力 (対入力 0.35% = 350k tokens / 100M)

EXPECTED_SLOT_COUNT: int = 25


def calc_agent_cost(
    cache_cost: float,
    input_cost: float,
    output_cost: float,
    cache_ratio: float = AGENT_CACHE_RATIO,
    input_ratio: float = AGENT_INPUT_RATIO,
    output_ratio: float = AGENT_OUTPUT_RATIO,
) -> float:
    """コーディングエージェント実効コスト (100M Input 規模) を算出."""
    return round(cache_ratio * cache_cost + input_ratio * input_cost + output_ratio * output_cost, 4)


def fmt_usd(val: float | None) -> str:
    """USD金額を適切な桁数で整形 ($0.10, $0.435, $10.00 など)."""
    if val is None:
        return "-"
    s = f"{val:.4f}".rstrip("0").rstrip(".")
    parts = s.split(".")
    if len(parts) == 1:
        return f"${parts[0]}.00"
    elif len(parts[1]) == 1:
        return f"${parts[0]}.{parts[1]}0"
    return f"${s}"


def load_slots_raw(slots_path: Path | None = None) -> list[dict[str, Any]]:
    """slots.json から生の辞書リストを読み込む."""
    path = slots_path or SLOTS_PATH
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "slots" in data and isinstance(data["slots"], list):
        return data["slots"]
    elif isinstance(data, list):
        return data
    return []


def load_archive_raw(archive_path: Path | None = None) -> list[dict[str, Any]]:
    """archive.json から生の辞書リストを読み込む."""
    path = archive_path or ARCHIVE_PATH
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    return []


def enrich_slot(slot: dict[str, Any]) -> dict[str, Any]:
    """スロットデータに実効値・合計値・エージェントコスト等を付加して正規化."""
    inp = float(slot.get("input_cost_per_1m", 0.0))
    cache_val = slot.get("cache_read_cost_per_1m")
    cache = float(cache_val) if cache_val is not None else inp
    out = float(slot.get("output_cost_per_1m", 0.0))
    tot = round(inp + out, 4)
    agent_cost = calc_agent_cost(cache, inp, out)

    return {
        "provider": str(slot.get("provider", "")).strip(),
        "slot": str(slot.get("slot", "")).strip(),
        "model": str(slot.get("model", "")).strip(),
        "input": inp,
        "cache": cache,
        "cache_raw": cache_val,
        "output": out,
        "total": tot,
        "agent_cost": agent_cost,
        "url": str(slot.get("reference_url", "")).strip(),
        "note": str(slot.get("note", "")).strip(),
        "color": PROVIDER_COLORS.get(str(slot.get("provider", "")), "#64748B"),
    }


def load_slots_data(slots_path: Path | None = None) -> list[dict[str, Any]]:
    """slots.json を読み込み、正規化済みのスロットリストを返す."""
    raw = load_slots_raw(slots_path)
    return [enrich_slot(s) for s in raw]


def validate_slots(slots_data: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    """slots.json のデータ整合性を検証."""
    errors: list[str] = []

    if len(slots_data) != EXPECTED_SLOT_COUNT:
        errors.append(f"スロット数が規定値と一致しません (期待: {EXPECTED_SLOT_COUNT} 件, 実際: {len(slots_data)} 件)")

    required_keys = ["provider", "slot", "model", "input_cost_per_1m", "output_cost_per_1m"]
    seen_slots: set[tuple[str, str]] = set()

    for idx, s in enumerate(slots_data, 1):
        # 必須キーチェック
        for k in required_keys:
            if k not in s or s[k] is None or (isinstance(s[k], str) and not s[k].strip()):
                errors.append(f"スロット #{idx}: 必須フィールド '{k}' が欠落または空です")

        prov = s.get("provider", "")
        slot_name = s.get("slot", "")
        key = (prov, slot_name)
        if key in seen_slots:
            errors.append(f"スロット重複: プロバイダー '{prov}' のスロット '{slot_name}' が重複しています")
        seen_slots.add(key)

        # プロバイダー定義チェック
        if prov and prov not in PROVIDER_ORDER:
            errors.append(f"スロット #{idx} ('{prov}'): 未知のプロバイダーです (PROVIDER_ORDER 未登録)")

        # 単価チェック (非負の数値)
        for cost_key in ["input_cost_per_1m", "output_cost_per_1m"]:
            val = s.get(cost_key)
            if val is not None:
                try:
                    num = float(val)
                    if num < 0:
                        errors.append(f"スロット #{idx} ('{prov}/{slot_name}'): '{cost_key}' が負の値です ({num})")
                except ValueError, TypeError:
                    errors.append(
                        f"スロット #{idx} ('{prov}/{slot_name}'): '{cost_key}' が数値に変換できません ({val})"
                    )

        cache_val = s.get("cache_read_cost_per_1m")
        if cache_val is not None:
            try:
                c_num = float(cache_val)
                if c_num < 0:
                    errors.append(
                        f"スロット #{idx} ('{prov}/{slot_name}'): 'cache_read_cost_per_1m' が負の値です ({c_num})"
                    )
            except ValueError, TypeError:
                errors.append(
                    f"スロット #{idx} ('{prov}/{slot_name}'): 'cache_read_cost_per_1m' が数値に変換できません ({cache_val})"
                )

    return (len(errors) == 0, errors)


def validate_archive(archive_data: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    """archive.json のデータ整合性を検証."""
    errors: list[str] = []
    required_keys = ["provider", "model", "input_cost_per_1m", "output_cost_per_1m", "archived_date"]

    for idx, item in enumerate(archive_data, 1):
        for k in required_keys:
            if k not in item or item[k] is None or (isinstance(item[k], str) and not item[k].strip()):
                errors.append(f"アーカイブ #{idx}: 必須フィールド '{k}' が欠落または空です")

        for cost_key in ["input_cost_per_1m", "output_cost_per_1m"]:
            val = item.get(cost_key)
            if val is not None:
                try:
                    num = float(val)
                    if num < 0:
                        errors.append(f"アーカイブ #{idx} ('{item.get('model')}'): '{cost_key}' が負の値です ({num})")
                except ValueError, TypeError:
                    errors.append(
                        f"アーカイブ #{idx} ('{item.get('model')}'): '{cost_key}' が数値に変換できません ({val})"
                    )

        cache_val = item.get("cache_read_cost_per_1m")
        if cache_val is not None:
            try:
                c_num = float(cache_val)
                if c_num < 0:
                    errors.append(
                        f"アーカイブ #{idx} ('{item.get('model')}'): 'cache_read_cost_per_1m' が負の値です ({c_num})"
                    )
            except ValueError, TypeError:
                errors.append(
                    f"アーカイブ #{idx} ('{item.get('model')}'): 'cache_read_cost_per_1m' が数値に変換できません ({cache_val})"
                )

        date_val = item.get("archived_date")
        if isinstance(date_val, str):
            parts = date_val.split("-")
            if len(parts) != 3 or not all(p.isdigit() for p in parts):
                errors.append(
                    f"アーカイブ #{idx} ('{item.get('model')}'): 'archived_date' の形式が不正です ({date_val})"
                )

    return (len(errors) == 0, errors)
