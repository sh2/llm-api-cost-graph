"""src/update_slot.py のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import update_slot
from common import load_slots_raw


def test_update_slot_execution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # テスト用の一時 slots.json と archive.json を準備
    dummy_slots = {
        "slots": [
            {
                "provider": "Google",
                "slot": "Flash",
                "model": "Gemini 3.8 Flash",
                "input_cost_per_1m": 0.75,
                "cache_read_cost_per_1m": 0.075,
                "output_cost_per_1m": 3.75,
                "reference_url": "https://ai.google.dev/pricing",
                "note": "old",
            }
        ]
    }
    real_slots = load_slots_raw()
    for s in real_slots:
        if not (s["provider"] == "Google" and s["slot"] == "Flash"):
            dummy_slots["slots"].append(dict(s))

    slots_file = tmp_path / "slots.json"
    archive_file = tmp_path / "archive.json"

    slots_file.write_text(json.dumps(dummy_slots, indent=2), encoding="utf-8")
    archive_file.write_text("[]", encoding="utf-8")

    monkeypatch.setattr(update_slot, "SLOTS_PATH", slots_file)
    monkeypatch.setattr(update_slot, "ARCHIVE_PATH", archive_file)

    # 1. 正常な更新
    test_args = [
        "update_slot.py",
        "--provider",
        "Google",
        "--slot",
        "Flash",
        "--model",
        "Gemini 3.9 Flash",
        "--input",
        "0.8",
        "--cache-read",
        "0.08",
        "--output",
        "4.0",
        "--note",
        "Updated",
    ]
    monkeypatch.setattr("sys.argv", test_args)
    update_slot.main()

    # slots.json の検証
    updated_slots = json.loads(slots_file.read_text(encoding="utf-8"))["slots"]
    target = [s for s in updated_slots if s["provider"] == "Google" and s["slot"] == "Flash"][0]
    assert target["model"] == "Gemini 3.9 Flash"
    assert target["input_cost_per_1m"] == 0.8
    assert target["cache_read_cost_per_1m"] == 0.08
    assert target["output_cost_per_1m"] == 4.0
    assert target["note"] == "Updated"

    # archive.json の検証
    archived = json.loads(archive_file.read_text(encoding="utf-8"))
    assert len(archived) == 1
    assert archived[0]["model"] == "Gemini 3.8 Flash"
    assert archived[0]["provider"] == "Google"
    assert archived[0]["slot"] == "Flash"

    # 2. --no-cache オプションの更新
    test_args_no_cache = [
        "update_slot.py",
        "--provider",
        "Google",
        "--slot",
        "Flash",
        "--model",
        "Gemini 4.0 Flash",
        "--input",
        "1.0",
        "--no-cache",
        "--output",
        "5.0",
    ]
    monkeypatch.setattr("sys.argv", test_args_no_cache)
    update_slot.main()

    updated_slots = json.loads(slots_file.read_text(encoding="utf-8"))["slots"]
    target = [s for s in updated_slots if s["provider"] == "Google" and s["slot"] == "Flash"][0]
    assert target["model"] == "Gemini 4.0 Flash"
    assert target["cache_read_cost_per_1m"] is None

    # archive にさらに1件追加されていること
    archived = json.loads(archive_file.read_text(encoding="utf-8"))
    assert len(archived) == 2
    assert archived[0]["model"] == "Gemini 3.9 Flash"
