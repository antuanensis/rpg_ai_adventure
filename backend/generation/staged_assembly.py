from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.models.generation import WorldGenerationStage


STAGE_FILE_NAMES: dict[WorldGenerationStage, str] = {
    "world_brief": "01_world_brief.json",
    "map": "02_map.json",
    "cast_and_objects": "03_cast_and_objects.json",
    "puzzles_and_quests": "04_puzzles_and_quests.json",
    "rules_and_endings": "05_rules_and_endings.json",
    "assembly": "06_assembly.json",
}


class StagedAssemblyError(ValueError):
    """Raised when staged JSON cannot be assembled into a raw world proposal."""


def assemble_staged_world(
    *,
    world_brief: dict[str, Any],
    room_map: dict[str, Any],
    cast_and_objects: dict[str, Any],
    puzzles_and_quests: dict[str, Any],
    rules_and_endings: dict[str, Any],
) -> dict[str, Any]:
    """Combine accepted staged outputs into a raw WorldContract-shaped object.

    This function intentionally performs only shallow structural checks. Pydantic
    parsing and deterministic world validation remain the authority for whether
    the assembled proposal is playable.
    """

    extensions = _brief_extensions(world_brief)
    assembled = {
        "world_id": _required_value("world_brief", world_brief, "world_id"),
        "title": _required_value("world_brief", world_brief, "title"),
        "genre": _required_value("world_brief", world_brief, "genre"),
        "tone": _required_list("world_brief", world_brief, "tone"),
        "rules": _required_list("world_brief", world_brief, "rules"),
        "forbidden_content": _required_list("world_brief", world_brief, "forbidden_content"),
        "starting_room_id": _required_value("map", room_map, "starting_room_id"),
        "rooms": _required_list("map", room_map, "rooms"),
        "entities": _required_list("cast_and_objects", cast_and_objects, "entities"),
        "items": _required_list("cast_and_objects", cast_and_objects, "items"),
        "npcs": _required_list("cast_and_objects", cast_and_objects, "npcs"),
        "puzzles": _required_list("puzzles_and_quests", puzzles_and_quests, "puzzles"),
        "quests": _required_list("puzzles_and_quests", puzzles_and_quests, "quests"),
        "interaction_rules": _required_list("rules_and_endings", rules_and_endings, "interaction_rules"),
        "endings": _required_list("rules_and_endings", rules_and_endings, "endings"),
        "allow_dead_npc_dialogue": world_brief.get("allow_dead_npc_dialogue", False),
        "extensions": extensions,
    }
    return assembled


def assemble_staged_world_from_files(
    *,
    world_brief_path: Path,
    map_path: Path,
    cast_and_objects_path: Path,
    puzzles_and_quests_path: Path,
    rules_and_endings_path: Path,
) -> dict[str, Any]:
    return assemble_staged_world(
        world_brief=load_stage_json(world_brief_path, stage="world_brief"),
        room_map=load_stage_json(map_path, stage="map"),
        cast_and_objects=load_stage_json(cast_and_objects_path, stage="cast_and_objects"),
        puzzles_and_quests=load_stage_json(puzzles_and_quests_path, stage="puzzles_and_quests"),
        rules_and_endings=load_stage_json(rules_and_endings_path, stage="rules_and_endings"),
    )


def load_stage_json(path: Path, *, stage: WorldGenerationStage) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise StagedAssemblyError(f"{stage} file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise StagedAssemblyError(f"{stage} file is not valid JSON: {exc.msg} at line {exc.lineno} column {exc.colno}") from exc
    if not isinstance(raw, dict):
        raise StagedAssemblyError(f"{stage} JSON must be an object")
    return raw


def default_stage_path(stage_dir: Path, stage: WorldGenerationStage) -> Path:
    return stage_dir / STAGE_FILE_NAMES[stage]


def _brief_extensions(world_brief: dict[str, Any]) -> dict[str, Any]:
    existing = world_brief.get("extensions", {})
    if not isinstance(existing, dict):
        raise StagedAssemblyError("world_brief.extensions must be an object when provided")

    consumed = {
        "world_id",
        "title",
        "genre",
        "tone",
        "rules",
        "forbidden_content",
        "allow_dead_npc_dialogue",
        "extensions",
    }
    extra_brief = {key: value for key, value in world_brief.items() if key not in consumed}
    if not extra_brief:
        return dict(existing)

    extensions = dict(existing)
    extensions["generation_brief"] = extra_brief
    return extensions


def _required_value(stage: str, payload: dict[str, Any], key: str) -> Any:
    if key not in payload:
        raise StagedAssemblyError(f"{stage} missing required key: {key}")
    return payload[key]


def _required_list(stage: str, payload: dict[str, Any], key: str) -> list[Any]:
    value = _required_value(stage, payload, key)
    if not isinstance(value, list):
        raise StagedAssemblyError(f"{stage}.{key} must be a list")
    return value
