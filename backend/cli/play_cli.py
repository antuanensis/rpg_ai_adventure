from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[2]))

from backend.core.rule_engine import RuleEngine, create_new_session
from backend.core.validators import validate_world
from backend.models.schemas import ActionRequest
from backend.storage.json_store import JsonStore


DEFAULT_WORLD_PATH = Path(__file__).resolve().parents[1] / "examples" / "gothic_manor_world.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Play the Labyrinth Engine deterministic CLI prototype.")
    parser.add_argument("world", nargs="?", default=str(DEFAULT_WORLD_PATH), help="Path to a world JSON file.")
    parser.add_argument("--save-file", help="Optional JSON save file to write after successful event commits.")
    parser.add_argument("--load-file", help="Optional JSON save file to resume.")
    args = parser.parse_args(argv)

    store = JsonStore()
    world = store.load_world(args.world)
    report = validate_world(world)
    if not report.is_valid:
        print("World validation failed:")
        for error in report.errors:
            print(f"- {error}")
        return 1

    if args.load_file:
        session, event_log = store.load_game(args.load_file)
    else:
        session = create_new_session(world)
        event_log = None
    engine = RuleEngine(world, session=session, event_log=event_log)

    print(f"{world.title}")
    print("Type 'help' for commands.")
    print()
    print(engine.describe_current_room())

    while True:
        try:
            raw = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue
        if raw.lower() in {"quit", "exit", "q"}:
            break
        if raw.lower() in {"help", "h", "?"}:
            print(_help_text())
            continue

        request = _parse_command(raw, engine)
        if request is None:
            print("I do not understand that command.")
            continue

        result = engine.handle(request)
        print(result.message)
        if args.save_file and result.events:
            store.save_game(args.save_file, engine.session, engine.event_log)
        if result.player_state.status == "completed":
            break

    if args.save_file:
        store.save_game(args.save_file, engine.session, engine.event_log)
    return 0


def _parse_command(raw: str, engine: RuleEngine) -> ActionRequest | None:
    lowered = raw.lower()
    if lowered in {"look", "l"}:
        return ActionRequest(action_type="look")
    if lowered in {"inventory", "inv", "i"}:
        return ActionRequest(action_type="inventory")
    if lowered == "debug":
        return ActionRequest(action_type="debug")
    if lowered == "finish":
        return ActionRequest(action_type="finish")
    if lowered.startswith("go "):
        return ActionRequest(action_type="move", direction=raw[3:].strip().lower())
    if lowered.startswith("move "):
        return ActionRequest(action_type="move", direction=raw[5:].strip().lower())
    if lowered.startswith("inspect "):
        target_id = _resolve(raw[8:].strip(), engine)
        return ActionRequest(action_type="inspect", target_id=target_id) if target_id else None
    if lowered.startswith("look at "):
        target_id = _resolve(raw[8:].strip(), engine)
        return ActionRequest(action_type="inspect", target_id=target_id) if target_id else None
    if lowered.startswith("open "):
        target_id = _resolve(raw[5:].strip(), engine)
        return ActionRequest(action_type="open", target_id=target_id) if target_id else None
    if lowered.startswith("take "):
        target_id = _resolve(raw[5:].strip(), engine)
        return ActionRequest(action_type="take", target_id=target_id) if target_id else None
    if lowered.startswith("talk to "):
        target_id = _resolve(raw[8:].strip(), engine)
        return ActionRequest(action_type="talk", target_id=target_id) if target_id else None
    if lowered.startswith("talk "):
        target_id = _resolve(raw[5:].strip(), engine)
        return ActionRequest(action_type="talk", target_id=target_id) if target_id else None
    if lowered.startswith("use ") and " on " in lowered:
        use_text = raw[4:]
        on_index = lowered[4:].find(" on ")
        item_text = use_text[:on_index]
        target_text = use_text[on_index + 4 :]
        item_id = _resolve(item_text.strip(), engine, include_visible=False, include_inventory=True)
        target_id = _resolve(target_text.strip(), engine, include_inventory=False)
        if item_id and target_id:
            return ActionRequest(action_type="use_item_on", item_id=item_id, target_id=target_id)
        return None
    if lowered.startswith("solve "):
        parts = raw[6:].strip().split(maxsplit=1)
        if not parts:
            return None
        puzzle_id = _resolve_puzzle(parts[0], engine)
        answer = parts[1] if len(parts) > 1 else None
        return ActionRequest(action_type="solve_puzzle", puzzle_id=puzzle_id, answer=answer) if puzzle_id else None
    return None


def _resolve(
    text: str,
    engine: RuleEngine,
    include_visible: bool = True,
    include_inventory: bool = True,
) -> str | None:
    normalized = _normalize(text)
    candidates: dict[str, str] = {}
    state = engine.state
    if include_visible:
        for entity in engine.state_engine.visible_entities(state):
            candidates[entity.entity_id] = entity.name
        for item in engine.state_engine.visible_items(state):
            candidates[item.item_id] = item.name
        for npc in engine.state_engine.visible_npcs(state):
            candidates[npc.npc_id] = npc.name
    if include_inventory:
        for item_id in state.inventory:
            item = engine.state_engine.items[item_id]
            candidates[item.item_id] = item.name
    if text in candidates:
        return text
    for id_, name in candidates.items():
        if normalized in {_normalize(id_), _normalize(name)}:
            return id_
    for id_, name in candidates.items():
        if normalized in _normalize(id_) or normalized in _normalize(name):
            return id_
    return None


def _resolve_puzzle(text: str, engine: RuleEngine) -> str | None:
    normalized = _normalize(text)
    state = engine.state
    candidates = {
        puzzle.puzzle_id: puzzle.name
        for puzzle in engine.world.puzzles
        if puzzle.location_id == state.current_room_id
    }
    if text in candidates:
        return text
    for puzzle_id, name in candidates.items():
        if normalized in {_normalize(puzzle_id), _normalize(name)}:
            return puzzle_id
    for puzzle_id, name in candidates.items():
        if normalized in _normalize(puzzle_id) or normalized in _normalize(name):
            return puzzle_id
    return None


def _normalize(value: str) -> str:
    return value.strip().casefold().replace(" ", "_")


def _help_text() -> str:
    return "\n".join(
        [
            "Commands:",
            "  look",
            "  go <direction>",
            "  inspect <thing>",
            "  open <container>",
            "  take <item>",
            "  use <item> on <target>",
            "  solve <puzzle> <answer>",
            "  talk to <npc>",
            "  inventory",
            "  debug",
            "  finish",
            "  quit",
        ]
    )


if __name__ == "__main__":
    raise SystemExit(main())
