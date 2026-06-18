from __future__ import annotations

from backend.core.validators import validate_world
from backend.generation.staged_assembly import StagedAssemblyError, assemble_staged_world
from backend.models.schemas import WorldContract


def test_assemble_staged_world_combines_accepted_stage_outputs(world):
    world_data = world.model_dump(mode="json")
    assembled = assemble_staged_world(
        world_brief={
            "world_id": world_data["world_id"],
            "title": world_data["title"],
            "genre": world_data["genre"],
            "tone": world_data["tone"],
            "rules": world_data["rules"],
            "forbidden_content": world_data["forbidden_content"],
            "story_objective": "Escape the manor after sealing the crypt.",
            "success_criteria": ["The main ending remains reachable."],
        },
        room_map={
            "starting_room_id": world_data["starting_room_id"],
            "rooms": world_data["rooms"],
        },
        cast_and_objects={
            "entities": world_data["entities"],
            "items": world_data["items"],
            "npcs": world_data["npcs"],
        },
        puzzles_and_quests={
            "puzzles": world_data["puzzles"],
            "quests": world_data["quests"],
        },
        rules_and_endings={
            "interaction_rules": world_data["interaction_rules"],
            "endings": world_data["endings"],
        },
    )

    parsed = WorldContract.model_validate(assembled)
    report = validate_world(parsed)
    assert report.is_valid, report.errors
    assert assembled["world_id"] == world.world_id
    assert assembled["allow_dead_npc_dialogue"] is False
    assert assembled["extensions"]["generation_brief"]["story_objective"] == "Escape the manor after sealing the crypt."
    assert "events" not in assembled


def test_assemble_staged_world_preserves_dead_npc_dialogue_value_for_schema_validation(world):
    world_data = world.model_dump(mode="json")
    assembled = assemble_staged_world(
        world_brief={
            "world_id": world_data["world_id"],
            "title": world_data["title"],
            "genre": world_data["genre"],
            "tone": world_data["tone"],
            "rules": world_data["rules"],
            "forbidden_content": world_data["forbidden_content"],
            "allow_dead_npc_dialogue": "false",
        },
        room_map={
            "starting_room_id": world_data["starting_room_id"],
            "rooms": world_data["rooms"],
        },
        cast_and_objects={
            "entities": world_data["entities"],
            "items": world_data["items"],
            "npcs": world_data["npcs"],
        },
        puzzles_and_quests={
            "puzzles": world_data["puzzles"],
            "quests": world_data["quests"],
        },
        rules_and_endings={
            "interaction_rules": world_data["interaction_rules"],
            "endings": world_data["endings"],
        },
    )

    parsed = WorldContract.model_validate(assembled)

    assert assembled["allow_dead_npc_dialogue"] == "false"
    assert parsed.allow_dead_npc_dialogue is False


def test_assemble_staged_world_rejects_missing_stage_keys(world):
    world_data = world.model_dump(mode="json")

    try:
        assemble_staged_world(
            world_brief={
                "world_id": world_data["world_id"],
                "title": world_data["title"],
                "genre": world_data["genre"],
                "tone": world_data["tone"],
                "rules": world_data["rules"],
                "forbidden_content": world_data["forbidden_content"],
            },
            room_map={"rooms": world_data["rooms"]},
            cast_and_objects={"entities": [], "items": [], "npcs": []},
            puzzles_and_quests={"puzzles": [], "quests": []},
            rules_and_endings={"interaction_rules": [], "endings": []},
        )
    except StagedAssemblyError as exc:
        assert "map missing required key: starting_room_id" in str(exc)
    else:
        raise AssertionError("expected missing map key to fail assembly")
