from __future__ import annotations

import json

from backend.models.generation import (
    GenerationRequest,
    WorldGenerationPromptPack,
    WorldGenerationStage,
    WorldGenerationStagePrompt,
)


def build_world_prompt(request: GenerationRequest) -> str:
    tones = ", ".join(request.tone) if request.tone else "coherent, inspectable, deterministic"
    constraints = "\n".join(f"- {key}: {value}" for key, value in sorted(request.constraints.items()))
    if not constraints:
        constraints = "- No extra constraints."
    return f"""Create a complete Labyrinth Engine WorldContract JSON object.

Requirements:
- genre: {request.genre}
- room_count: {request.room_count}
- tone: {tones}
- seed: {request.seed}
- include deterministic rooms, entities, items, NPCs, puzzles, quests, interaction_rules, and endings
- all state-changing mechanics must be represented as deterministic events
- do not include gameplay event logs, sessions, save data, API keys, or image-generation data
- output only JSON

Additional constraints:
{constraints}
"""


def build_world_prompt_pack(request: GenerationRequest) -> WorldGenerationPromptPack:
    """Build fixed-format prompts for staged initial world generation."""

    stage_prompts = [
        _stage_prompt(
            request,
            stage="world_brief",
            title="World brief",
            expected_format=_world_brief_format(),
            instructions=[
                "Create only the high-level design brief for this world.",
                "Do not create rooms, items, NPCs, puzzles, rules, endings, events, or saves in this stage.",
                "The world_id must be stable, lowercase, and use underscores.",
                "Do not copy angle-bracket placeholders; every ID must be a concrete schema-valid value.",
            ],
        ),
        _stage_prompt(
            request,
            stage="map",
            title="Room map",
            expected_format=_map_format(),
            depends_on=["world_brief"],
            instructions=[
                "Create the room graph only.",
                f"Create exactly {request.room_count} rooms unless the prior brief explicitly explains a smaller valid scope.",
                "Use stable room_id and exit_id values, never numeric IDs.",
                "Reference entities, items, and NPCs only by planned stable IDs; their full definitions come in the next stage.",
            ],
        ),
        _stage_prompt(
            request,
            stage="cast_and_objects",
            title="Cast and objects",
            expected_format=_cast_and_objects_format(),
            depends_on=["world_brief", "map"],
            instructions=[
                "Define entities, items, and NPCs that fit the accepted brief and room map.",
                "Every location_id must reference a room_id from the accepted map.",
                "Include inspectable content, dialogue seeds, and quest relevance where useful.",
                "Do not create puzzles, quests, interaction rules, endings, events, or saves in this stage.",
            ],
        ),
        _stage_prompt(
            request,
            stage="puzzles_and_quests",
            title="Puzzles and quests",
            expected_format=_puzzles_and_quests_format(),
            depends_on=["world_brief", "map", "cast_and_objects"],
            instructions=[
                "Define bounded puzzles and quest goals using IDs from prior accepted stages.",
                "Every puzzle must have solution_answer or solution_item_id.",
                "Every required event must use EVENT_TYPE:target_id form.",
                "Keep requirements achievable from the room graph and available items.",
            ],
        ),
        _stage_prompt(
            request,
            stage="rules_and_endings",
            title="Rules and endings",
            expected_format=_rules_and_endings_format(),
            depends_on=["world_brief", "map", "cast_and_objects", "puzzles_and_quests"],
            instructions=[
                "Define deterministic interaction rules and endings using IDs from prior accepted stages.",
                "Rules may emit events but must not include an event log.",
                "Ending requirements must be reachable through accepted puzzle, quest, and rule events.",
            ],
        ),
        _stage_prompt(
            request,
            stage="assembly",
            title="WorldContract assembly",
            expected_format=_assembly_format(),
            depends_on=["world_brief", "map", "cast_and_objects", "puzzles_and_quests", "rules_and_endings"],
            instructions=[
                "Assemble the accepted stage outputs into one complete WorldContract JSON object.",
                "Output the bare WorldContract object only; do not wrap it in worldContract or any other key.",
                "Copy accepted arrays and scalar values from PRIOR_STAGE_JSON; the expected format is only a schema example.",
                "Do not invent new gameplay IDs unless required to repair an internal reference.",
                "Use concrete schema-valid values for every required field; never copy placeholder text from examples.",
                "The top-level rules field must be a list of strings, not rule/effect objects.",
                "Every ending must include ending_id, name, description, quest_id, room_id, and required_events.",
                "Do not include sessions, saves, event logs, API keys, image data, or commentary.",
            ],
        ),
    ]
    return WorldGenerationPromptPack(
        request_id=request.request_id,
        seed=request.seed,
        genre=request.genre,
        room_count=request.room_count,
        tone=request.tone,
        prompts=stage_prompts,
    )


def _stage_prompt(
    request: GenerationRequest,
    *,
    stage: WorldGenerationStage,
    title: str,
    expected_format: dict,
    instructions: list[str],
    depends_on: list[WorldGenerationStage] | None = None,
) -> WorldGenerationStagePrompt:
    dependencies = depends_on or []
    tones = ", ".join(request.tone) if request.tone else "coherent, inspectable, deterministic"
    constraints = _constraints_text(request)
    dependency_text = ", ".join(dependencies) if dependencies else "none"
    prior_context = (
        "No prior stage JSON is required for this first stage."
        if not dependencies
        else "Paste the accepted JSON from prior stages after PRIOR_STAGE_JSON before running this prompt."
    )
    instruction_text = "\n".join(f"- {instruction}" for instruction in instructions)
    expected_json = json.dumps(expected_format, indent=2, sort_keys=True)
    prompt = f"""Labyrinth Engine staged world generation.

Stage: {stage}
Title: {title}
Depends on: {dependency_text}

Request:
- request_id: {request.request_id}
- genre: {request.genre}
- room_count: {request.room_count}
- tone: {tones}
- seed: {request.seed}

Rules:
- Output only one valid JSON object matching the expected format.
- Use stable lowercase snake_case IDs, never display names or numeric IDs.
- Treat previous stage JSON as accepted facts when provided.
- Do not include markdown fences, comments, or explanatory prose.
- Do not create gameplay sessions, saves, event logs, API keys, or image-generation data.
- LLM output is proposal data; deterministic validators decide acceptance.

Stage instructions:
{instruction_text}

Additional constraints:
{constraints}

Expected format example:
{expected_json}

PRIOR_STAGE_JSON:
{prior_context}
"""
    return WorldGenerationStagePrompt(
        stage=stage,
        title=title,
        prompt=prompt,
        expected_format=expected_format,
        depends_on=dependencies,
    )


def _constraints_text(request: GenerationRequest) -> str:
    if not request.constraints:
        return "- No extra constraints."
    return "\n".join(f"- {key}: {value}" for key, value in sorted(request.constraints.items()))


def _world_brief_format() -> dict:
    return {
        "world_id": "world_gallery_escape",
        "title": "Short title",
        "genre": "gothic_survival_horror",
        "tone": ["gothic", "inspectable"],
        "rules": [
            "State changes happen only through deterministic events.",
            "All important clues are inspectable before they are required.",
        ],
        "forbidden_content": ["unfair instant death", "unannounced puzzle solutions"],
        "story_objective": "One sentence objective for the run.",
        "success_criteria": ["What must be true for the main ending to be reachable."],
    }


def _map_format() -> dict:
    return {
        "starting_room_id": "room_entry",
        "rooms": [
            {
                "room_id": "room_entry",
                "name": "Entry Hall",
                "description": "Inspectable room description.",
                "room_type": "interior",
                "exits": [
                    {
                        "exit_id": "exit_entry_north",
                        "direction": "north",
                        "target_room_id": "room_gallery",
                        "locked": False,
                        "required_item_id": None,
                        "required_puzzle_id": None,
                        "description": "What the player sees in this direction.",
                    }
                ],
                "entities": ["entity_portrait"],
                "items": ["item_rusted_key"],
                "npcs": ["npc_keeper"],
                "hidden": False,
            },
            {
                "room_id": "room_gallery",
                "name": "Portrait Gallery",
                "description": "A second inspectable room description.",
                "room_type": "interior",
                "exits": [
                    {
                        "exit_id": "exit_gallery_north",
                        "direction": "north",
                        "target_room_id": "room_final",
                        "locked": True,
                        "required_item_id": "item_rusted_key",
                        "required_puzzle_id": None,
                        "description": "A locked way toward the ending room.",
                    }
                ],
                "entities": [],
                "items": [],
                "npcs": [],
                "hidden": False,
            },
            {
                "room_id": "room_final",
                "name": "Final Chamber",
                "description": "The room where the main ending can be triggered.",
                "room_type": "interior",
                "exits": [],
                "entities": [],
                "items": [],
                "npcs": [],
                "hidden": False,
            }
        ],
    }


def _cast_and_objects_format() -> dict:
    return {
        "entities": [
            {
                "entity_id": "entity_portrait",
                "name": "Faded Portrait",
                "entity_type": "decoration",
                "description": "Inspectable object description.",
                "location_id": "room_entry",
                "visible": True,
                "portable": False,
                "tags": ["inspectable"],
                "interactions": ["inspect"],
                "contains": [],
                "state": {},
            }
        ],
        "items": [
            {
                "item_id": "item_rusted_key",
                "name": "Rusted Key",
                "item_type": "key",
                "description": "Portable item description.",
                "location_id": "room_entry",
                "portable": True,
                "stackable": False,
                "durability": None,
                "tags": ["key"],
                "quest_relevance": "What this item unlocks or reveals.",
                "usable_on": ["exit_entry_north"],
                "lore": "Optional lore.",
                "visible": True,
            }
        ],
        "npcs": [
            {
                "npc_id": "npc_keeper",
                "name": "The Keeper",
                "role": "witness",
                "location_id": "room_entry",
                "alive": True,
                "hostile": False,
                "background": "Short background.",
                "motivation": "What the NPC wants.",
                "knowledge": ["A useful fact the player can learn."],
                "secrets": ["A secret that can become relevant later."],
                "dialogue": ["One in-character line."],
                "dialogue_style": "quiet and evasive",
                "quest_relevance": "How this NPC supports the objective.",
            }
        ],
    }


def _puzzles_and_quests_format() -> dict:
    return {
        "puzzles": [
            {
                "puzzle_id": "puzzle_gallery_lock",
                "name": "Gallery Lock",
                "puzzle_type": "item_gate",
                "description": "What the player must understand.",
                "location_id": "room_gallery",
                "target_id": "exit_gallery_north",
                "required_items": ["item_rusted_key"],
                "required_clues": [],
                "solution_answer": None,
                "solution_item_id": "item_rusted_key",
                "effects": [
                    {
                        "event_type": "DOOR_UNLOCKED",
                        "target_id": "exit_gallery_north",
                        "payload": {},
                        "narration": "The lock yields.",
                    }
                ],
                "hints": ["Where the needed item can be found."],
            }
        ],
        "quests": [
            {
                "goal_id": "quest_escape",
                "description": "Complete the main objective.",
                "required_events": ["DOOR_UNLOCKED:exit_gallery_north"],
                "ending_trigger": {
                    "action_type": "finish",
                    "room_id": "room_final",
                    "target_id": "ending_escape",
                    "item_id": None,
                },
            }
        ],
    }


def _rules_and_endings_format() -> dict:
    return {
        "interaction_rules": [
            {
                "rule_id": "rule_unlock_gallery",
                "trigger": {
                    "action_type": "use_item_on",
                    "item_id": "item_rusted_key",
                    "target_id": "exit_gallery_north",
                    "puzzle_id": None,
                },
                "conditions": [
                    {
                        "condition_type": "inventory_contains",
                        "item_id": "item_rusted_key",
                        "room_id": None,
                        "entity_id": None,
                        "puzzle_id": None,
                        "clue_id": None,
                        "event_type": None,
                        "target_id": None,
                        "key": None,
                        "value": None,
                    }
                ],
                "effects": [
                    {
                        "event_type": "DOOR_UNLOCKED",
                        "target_id": "exit_gallery_north",
                        "payload": {},
                        "narration": "The way opens.",
                    }
                ],
                "narration": "The key turns with effort.",
            }
        ],
        "endings": [
            {
                "ending_id": "ending_escape",
                "name": "Escape",
                "description": "The final outcome text.",
                "quest_id": "quest_escape",
                "room_id": "room_final",
                "required_events": ["DOOR_UNLOCKED:exit_gallery_north"],
            }
        ],
    }


def _assembly_format() -> dict:
    return {
        "world_id": "world_gallery_escape",
        "title": "Gallery Escape",
        "genre": "gothic_survival_horror",
        "tone": ["gothic", "inspectable"],
        "rules": [
            "State changes happen only through deterministic events.",
            "All important clues are inspectable before they are required.",
        ],
        "forbidden_content": ["unfair instant death", "unannounced puzzle solutions"],
        "starting_room_id": "room_entry",
        "rooms": _map_format()["rooms"],
        "entities": _cast_and_objects_format()["entities"],
        "items": _cast_and_objects_format()["items"],
        "npcs": _cast_and_objects_format()["npcs"],
        "puzzles": _puzzles_and_quests_format()["puzzles"],
        "quests": _puzzles_and_quests_format()["quests"],
        "interaction_rules": _rules_and_endings_format()["interaction_rules"],
        "endings": _rules_and_endings_format()["endings"],
        "allow_dead_npc_dialogue": False,
        "extensions": {},
    }
