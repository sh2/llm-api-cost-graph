"""src/common.py のユニットテスト."""

from __future__ import annotations

from common import (
    EXPECTED_SLOT_COUNT,
    calc_agent_cost,
    enrich_slot,
    fmt_usd,
    load_archive_raw,
    load_slots_raw,
    validate_archive,
    validate_slots,
)


class TestCalcAgentCost:
    """エージェント想定実効コスト計算のテスト."""

    def test_standard_case(self):
        # Cache $0.20, Input $2.00, Output $10.00 (100M Input Scale)
        # 99.0 * 0.20 + 1.0 * 2.00 + 0.35 * 10.00 = 19.80 + 2.00 + 3.50 = 25.30
        cost = calc_agent_cost(cache_cost=0.20, input_cost=2.00, output_cost=10.00)
        assert cost == 25.30

    def test_zero_cost(self):
        cost = calc_agent_cost(0.0, 0.0, 0.0)
        assert cost == 0.0

    def test_custom_ratios(self):
        cost = calc_agent_cost(
            cache_cost=1.0,
            input_cost=10.0,
            output_cost=20.0,
            cache_ratio=0.8,
            input_ratio=0.2,
            output_ratio=0.01,
        )
        # 0.8 * 1.0 + 0.2 * 10.0 + 0.01 * 20.0 = 0.8 + 2.0 + 0.2 = 3.0
        assert cost == 3.0


class TestFmtUSD:
    """USD金額フォーマット関数のテスト."""

    def test_none_value(self):
        assert fmt_usd(None) == "-"

    def test_small_values(self):
        assert fmt_usd(0.0037) == "$0.0037"
        assert fmt_usd(0.0001) == "$0.0001"

    def test_sub_dollar_values(self):
        assert fmt_usd(0.253) == "$0.253"
        assert fmt_usd(0.1) == "$0.10"
        assert fmt_usd(0.05) == "$0.05"

    def test_dollar_values(self):
        assert fmt_usd(1.0) == "$1.00"
        assert fmt_usd(10.0) == "$10.00"
        assert fmt_usd(12.5) == "$12.50"
        assert fmt_usd(14.0) == "$14.00"


class TestEnrichSlot:
    """スロットデータ正規化・エンリッチ処理のテスト."""

    def test_enrich_with_cache(self):
        raw = {
            "provider": "Anthropic",
            "slot": "Sonnet",
            "model": "Claude Sonnet 5",
            "input_cost_per_1m": 2.0,
            "cache_read_cost_per_1m": 0.2,
            "output_cost_per_1m": 10.0,
            "reference_url": "https://example.com",
            "note": "GA",
        }
        res = enrich_slot(raw)
        assert res["provider"] == "Anthropic"
        assert res["input"] == 2.0
        assert res["cache"] == 0.2
        assert res["output"] == 10.0
        assert res["total"] == 12.0
        assert res["agent_cost"] == 25.30
        assert res["color"] == "#CC785C"

    def test_enrich_fallback_without_cache(self):
        raw = {
            "provider": "OpenAI",
            "slot": "Terra",
            "model": "GPT-5.6 Terra",
            "input_cost_per_1m": 2.0,
            "output_cost_per_1m": 12.0,
        }
        res = enrich_slot(raw)
        # cache_read がない場合は input と同額になる
        assert res["cache"] == 2.0
        assert res["agent_cost"] == round(99.0 * 2.0 + 1.0 * 2.0 + 0.35 * 12.0, 4)


class TestValidateSlots:
    """slots.json バリデーションのテスト."""

    def test_actual_slots_file_valid(self):
        slots = load_slots_raw()
        valid, errors = validate_slots(slots)
        assert valid, f"Actual slots.json should be valid, but got errors: {errors}"
        assert len(errors) == 0
        assert len(slots) == EXPECTED_SLOT_COUNT

    def test_count_mismatch(self):
        valid, errors = validate_slots([])
        assert not valid
        assert any("スロット数が規定値と一致しません" in e for e in errors)

    def test_missing_required_key(self):
        slots = load_slots_raw()
        bad_slots = [dict(s) for s in slots]
        del bad_slots[0]["input_cost_per_1m"]
        valid, errors = validate_slots(bad_slots)
        assert not valid
        assert any("input_cost_per_1m" in e for e in errors)

    def test_unknown_provider(self):
        slots = load_slots_raw()
        bad_slots = [dict(s) for s in slots]
        bad_slots[0]["provider"] = "UnknownAI"
        valid, errors = validate_slots(bad_slots)
        assert not valid
        assert any("未知のプロバイダー" in e for e in errors)

    def test_negative_cost(self):
        slots = load_slots_raw()
        bad_slots = [dict(s) for s in slots]
        bad_slots[0]["input_cost_per_1m"] = -1.0
        valid, errors = validate_slots(bad_slots)
        assert not valid
        assert any("負の値" in e for e in errors)

    def test_duplicate_slot(self):
        slots = load_slots_raw()
        bad_slots = [dict(s) for s in slots]
        bad_slots[1]["slot"] = bad_slots[0]["slot"]
        bad_slots[1]["provider"] = bad_slots[0]["provider"]
        valid, errors = validate_slots(bad_slots)
        assert not valid
        assert any("重複" in e for e in errors)


class TestValidateArchive:
    """archive.json バリデーションのテスト."""

    def test_actual_archive_file_valid(self):
        archive = load_archive_raw()
        valid, errors = validate_archive(archive)
        assert valid, f"Actual archive.json should be valid, but got errors: {errors}"
        assert len(errors) == 0
        assert len(archive) >= 50

    def test_missing_model_key(self):
        bad_archive = [
            {"provider": "Meta", "input_cost_per_1m": 0.1, "output_cost_per_1m": 0.2, "archived_date": "2026-08-15"}
        ]
        valid, errors = validate_archive(bad_archive)
        assert not valid
        assert any("model" in e for e in errors)

    def test_invalid_date_format(self):
        bad_archive = [
            {
                "provider": "Meta",
                "model": "Test",
                "input_cost_per_1m": 0.1,
                "output_cost_per_1m": 0.2,
                "archived_date": "2026/08/15",
            }
        ]
        valid, errors = validate_archive(bad_archive)
        assert not valid
        assert any("archived_date" in e for e in errors)
