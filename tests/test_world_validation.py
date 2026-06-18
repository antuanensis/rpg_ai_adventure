from __future__ import annotations

from pathlib import Path

import pytest

from backend.core.validators import validate_world
from backend.models.schemas import WorldContract
from backend.storage.json_store import JsonStore


INVALID_WORLD_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "backend" / "examples" / "invalid_worlds"


def test_example_world_contract_is_valid(world):
    report = validate_world(world)

    assert report.is_valid, report.errors
    assert len(world.rooms) == 6
    assert len(world.entities) + len(world.items) >= 8
    assert len(world.npcs) == 2
    assert len(world.quests) == 1
    assert len(world.puzzles) == 2
    assert len(world.endings) == 1
    assert "room_crypt" in report.reachable_rooms
    assert "ENDING_TRIGGERED:ending_seal_manor" in report.reachable_event_specs


def test_validator_rejects_missing_room_reference(world):
    data = world.model_dump(mode="json")
    data["rooms"][0]["exits"][0]["target_room_id"] = "room_nowhere"
    broken_world = WorldContract.model_validate(data)

    report = validate_world(broken_world)

    assert not report.is_valid
    assert any("room_nowhere" in error for error in report.errors)


def test_validator_rejects_impossible_lock(world):
    data = world.model_dump(mode="json")
    data["interaction_rules"] = [
        rule
        for rule in data["interaction_rules"]
        if rule["rule_id"] != "rule_unlock_gallery_door"
    ]
    broken_world = WorldContract.model_validate(data)

    report = validate_world(broken_world)

    assert not report.is_valid
    assert any("exit_foyer_gallery is locked" in error for error in report.errors)


def test_validator_rejects_unsatisfied_quest_dependency(world):
    data = world.model_dump(mode="json")
    data["quests"][0]["required_events"].append("ITEM_ACQUIRED:item_missing_relic")
    broken_world = WorldContract.model_validate(data)

    report = validate_world(broken_world)

    assert not report.is_valid
    assert any("item_missing_relic" in error for error in report.errors)


def test_validator_quality_warnings_do_not_block_valid_world(world):
    data = world.model_dump(mode="json")
    data["tone"] = []
    data["rules"] = []
    data["forbidden_content"] = []
    for npc in data["npcs"]:
        npc["dialogue"] = []
    for puzzle in data["puzzles"]:
        puzzle["hints"] = []
    crypt = next(room for room in data["rooms"] if room["room_id"] == "room_crypt")
    crypt["entities"] = []
    crypt["items"] = []
    crypt["npcs"] = []
    weak_world = WorldContract.model_validate(data)

    report = validate_world(weak_world)

    assert report.is_valid, report.errors
    assert "world has no tone guidance" in report.warnings
    assert "world has no player-facing rules guidance" in report.warnings
    assert "world has no forbidden_content safety guidance" in report.warnings
    assert "room_crypt has no inspectable content, items, NPCs, or puzzles" in report.warnings
    assert any("has no dialogue lines" in warning for warning in report.warnings)
    assert any("has no hints" in warning for warning in report.warnings)


@pytest.mark.parametrize(
    ("fixture_name", "expected_error"),
    [
        ("missing_exit_target.json", "targets missing room room_missing"),
        ("locked_exit_without_unlock.json", "exit_entry_north is locked but no rule or puzzle can unlock it"),
        ("unsatisfied_ending_dependency.json", "ending_escape has unsatisfied dependencies"),
    ],
)
def test_invalid_world_fixtures_remain_validator_regressions(fixture_name, expected_error):
    broken_world = JsonStore().load_world(INVALID_WORLD_FIXTURE_DIR / fixture_name)

    report = validate_world(broken_world)

    assert not report.is_valid
    assert any(expected_error in error for error in report.errors)
