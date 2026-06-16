from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from backend.models.schemas import InteractionRule, PuzzleEffect, RuleCondition, RuleEffect, WorldContract


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    reachable_rooms: set[str] = field(default_factory=set)
    reachable_event_specs: set[str] = field(default_factory=set)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def validate_world(world: WorldContract) -> ValidationReport:
    report = ValidationReport()
    room_ids = set(world.room_map())
    entity_ids = set(world.entity_map())
    item_ids = set(world.item_map())
    npc_ids = set(world.npc_map())
    puzzle_ids = set(world.puzzle_map())
    quest_ids = set(world.quest_map())
    ending_ids = set(world.ending_map())
    exit_ids = {exit_.exit_id for room in world.rooms for exit_ in room.exits}
    known_ids = world.known_target_ids()

    _check_cross_group_duplicate_ids(world, report)

    if world.starting_room_id not in room_ids:
        report.errors.append(f"starting room does not exist: {world.starting_room_id}")

    produced_item_ids = _produced_item_ids(world)

    for room in world.rooms:
        seen_directions: set[str] = set()
        for exit_ in room.exits:
            direction = exit_.direction.lower()
            if direction in seen_directions:
                report.errors.append(f"{room.room_id} has duplicate exit direction {exit_.direction}")
            seen_directions.add(direction)
            if exit_.target_room_id not in room_ids:
                report.errors.append(f"{room.room_id}.{exit_.direction} targets missing room {exit_.target_room_id}")
            if exit_.required_item_id and exit_.required_item_id not in item_ids:
                report.errors.append(f"{exit_.exit_id} requires missing item {exit_.required_item_id}")
            if exit_.required_puzzle_id and exit_.required_puzzle_id not in puzzle_ids:
                report.errors.append(f"{exit_.exit_id} requires missing puzzle {exit_.required_puzzle_id}")
            if exit_.locked and not _exit_can_be_unlocked(world, exit_.exit_id, exit_.required_puzzle_id):
                report.errors.append(f"{exit_.exit_id} is locked but no rule or puzzle can unlock it")
        for entity_id in room.entities:
            if entity_id not in entity_ids:
                report.errors.append(f"{room.room_id} references missing entity {entity_id}")
            elif world.entity_map()[entity_id].location_id != room.room_id:
                report.errors.append(f"{entity_id} is listed in {room.room_id} but located elsewhere")
        for item_id in room.items:
            if item_id not in item_ids:
                report.errors.append(f"{room.room_id} references missing item {item_id}")
            elif world.item_map()[item_id].location_id != room.room_id:
                report.errors.append(f"{item_id} is listed in {room.room_id} but located elsewhere")
        for npc_id in room.npcs:
            if npc_id not in npc_ids:
                report.errors.append(f"{room.room_id} references missing NPC {npc_id}")
            elif world.npc_map()[npc_id].location_id != room.room_id:
                report.errors.append(f"{npc_id} is listed in {room.room_id} but located elsewhere")

    for entity in world.entities:
        if entity.location_id not in room_ids:
            report.errors.append(f"{entity.entity_id} has missing room location {entity.location_id}")
        for item_id in entity.contains:
            if item_id not in item_ids:
                report.errors.append(f"{entity.entity_id} contains missing item {item_id}")

    for item in world.items:
        if item.location_id is None:
            if item.item_id not in produced_item_ids:
                report.errors.append(f"{item.item_id} has no starting location and is not produced by any rule")
            continue
        if item.location_id in room_ids:
            continue
        if item.location_id in entity_ids:
            container = world.entity_map()[item.location_id]
            if item.item_id not in container.contains:
                report.errors.append(f"{item.item_id} is located in {container.entity_id} but not listed in contains")
            continue
        report.errors.append(f"{item.item_id} has missing location {item.location_id}")

    for npc in world.npcs:
        if npc.location_id not in room_ids:
            report.errors.append(f"{npc.npc_id} has missing room location {npc.location_id}")
        if not npc.alive and npc.dialogue and not world.allow_dead_npc_dialogue:
            report.errors.append(f"{npc.npc_id} is dead but has dialogue in a world that forbids dead NPC speech")

    for puzzle in world.puzzles:
        if puzzle.location_id not in room_ids:
            report.errors.append(f"{puzzle.puzzle_id} has missing room location {puzzle.location_id}")
        if puzzle.target_id and puzzle.target_id not in known_ids:
            report.errors.append(f"{puzzle.puzzle_id} targets missing object {puzzle.target_id}")
        for item_id in puzzle.required_items:
            if item_id not in item_ids:
                report.errors.append(f"{puzzle.puzzle_id} requires missing item {item_id}")
            elif not world.item_map()[item_id].portable:
                report.errors.append(f"{puzzle.puzzle_id} requires non-portable inventory item {item_id}")
        for clue_id in puzzle.required_clues:
            if clue_id not in known_ids:
                report.errors.append(f"{puzzle.puzzle_id} requires missing clue {clue_id}")
        if puzzle.solution_item_id and puzzle.solution_item_id not in item_ids:
            report.errors.append(f"{puzzle.puzzle_id} solution item is missing: {puzzle.solution_item_id}")
        _check_effects(puzzle.effects, known_ids, exit_ids, item_ids, entity_ids, puzzle_ids, quest_ids, ending_ids, report)

    for rule in world.interaction_rules:
        _check_rule(rule, known_ids, exit_ids, item_ids, entity_ids, puzzle_ids, quest_ids, ending_ids, report)

    for quest in world.quests:
        if quest.ending_trigger.room_id not in room_ids:
            report.errors.append(f"{quest.goal_id} ending trigger room is missing: {quest.ending_trigger.room_id}")
        if quest.ending_trigger.target_id and quest.ending_trigger.target_id not in known_ids:
            report.errors.append(f"{quest.goal_id} ending trigger target is missing: {quest.ending_trigger.target_id}")
        if quest.ending_trigger.item_id and quest.ending_trigger.item_id not in item_ids:
            report.errors.append(f"{quest.goal_id} ending trigger item is missing: {quest.ending_trigger.item_id}")
        _check_event_specs(quest.required_events, known_ids, report, owner_id=quest.goal_id)

    for ending in world.endings:
        if ending.quest_id not in quest_ids:
            report.errors.append(f"{ending.ending_id} references missing quest {ending.quest_id}")
        if ending.room_id not in room_ids:
            report.errors.append(f"{ending.ending_id} references missing room {ending.room_id}")
        _check_event_specs(ending.required_events, known_ids, report, owner_id=ending.ending_id)

    _add_quality_warnings(world, report)

    if not report.errors:
        reachable_rooms, reachable_specs = _simulate_reachability(world)
        report.reachable_rooms = reachable_rooms
        report.reachable_event_specs = reachable_specs
        for room in world.rooms:
            if not room.hidden and room.room_id not in reachable_rooms:
                report.errors.append(f"{room.room_id} is not reachable from {world.starting_room_id}")
        for quest in world.quests:
            missing = sorted(set(quest.required_events) - reachable_specs)
            if missing:
                report.errors.append(f"{quest.goal_id} has unsatisfied dependencies: {', '.join(missing)}")
        for ending in world.endings:
            missing = sorted(set(ending.required_events) - reachable_specs)
            if missing:
                report.errors.append(f"{ending.ending_id} has unsatisfied dependencies: {', '.join(missing)}")
            if ending.room_id not in reachable_rooms:
                report.errors.append(f"{ending.ending_id} ending room is unreachable: {ending.room_id}")

    return report


def _add_quality_warnings(world: WorldContract, report: ValidationReport) -> None:
    """Flag weak authored/generated worlds without blocking deterministic validity."""
    if not world.tone:
        report.warnings.append("world has no tone guidance")
    if not world.rules:
        report.warnings.append("world has no player-facing rules guidance")
    if not world.forbidden_content:
        report.warnings.append("world has no forbidden_content safety guidance")

    puzzle_rooms = {puzzle.location_id for puzzle in world.puzzles}
    for room in world.rooms:
        if room.hidden:
            continue
        if not (room.entities or room.items or room.npcs or room.room_id in puzzle_rooms):
            report.warnings.append(f"{room.room_id} has no inspectable content, items, NPCs, or puzzles")

    for npc in world.npcs:
        if npc.alive and not npc.dialogue:
            report.warnings.append(f"{npc.npc_id} has no dialogue lines")

    for puzzle in world.puzzles:
        if not puzzle.hints:
            report.warnings.append(f"{puzzle.puzzle_id} has no hints")


def assert_world_valid(world: WorldContract) -> None:
    report = validate_world(world)
    if not report.is_valid:
        raise ValueError("\n".join(report.errors))


def _check_cross_group_duplicate_ids(world: WorldContract, report: ValidationReport) -> None:
    all_ids: list[str] = []
    all_ids.extend(room.room_id for room in world.rooms)
    all_ids.extend(exit_.exit_id for room in world.rooms for exit_ in room.exits)
    all_ids.extend(entity.entity_id for entity in world.entities)
    all_ids.extend(item.item_id for item in world.items)
    all_ids.extend(npc.npc_id for npc in world.npcs)
    all_ids.extend(puzzle.puzzle_id for puzzle in world.puzzles)
    all_ids.extend(quest.goal_id for quest in world.quests)
    all_ids.extend(rule.rule_id for rule in world.interaction_rules)
    all_ids.extend(ending.ending_id for ending in world.endings)
    duplicates = sorted({id_ for id_ in all_ids if all_ids.count(id_) > 1})
    for duplicate in duplicates:
        report.errors.append(f"duplicate id across world contract: {duplicate}")


def _produced_item_ids(world: WorldContract) -> set[str]:
    produced: set[str] = set()
    for effect in _all_effects(world):
        if effect.event_type == "ITEM_ACQUIRED" and effect.target_id:
            produced.add(effect.target_id)
    return produced


def _exit_can_be_unlocked(world: WorldContract, exit_id: str, required_puzzle_id: str | None) -> bool:
    if required_puzzle_id:
        return True
    return any(effect.event_type == "DOOR_UNLOCKED" and effect.target_id == exit_id for effect in _all_effects(world))


def _all_effects(world: WorldContract) -> list[RuleEffect | PuzzleEffect]:
    effects: list[RuleEffect | PuzzleEffect] = []
    for puzzle in world.puzzles:
        effects.extend(puzzle.effects)
    for rule in world.interaction_rules:
        effects.extend(rule.effects)
    return effects


def _check_rule(
    rule: InteractionRule,
    known_ids: set[str],
    exit_ids: set[str],
    item_ids: set[str],
    entity_ids: set[str],
    puzzle_ids: set[str],
    quest_ids: set[str],
    ending_ids: set[str],
    report: ValidationReport,
) -> None:
    trigger = rule.trigger
    if trigger.item_id and trigger.item_id not in item_ids:
        report.errors.append(f"{rule.rule_id} trigger item is missing: {trigger.item_id}")
    if trigger.target_id and trigger.target_id not in known_ids:
        report.errors.append(f"{rule.rule_id} trigger target is missing: {trigger.target_id}")
    if trigger.puzzle_id and trigger.puzzle_id not in puzzle_ids:
        report.errors.append(f"{rule.rule_id} trigger puzzle is missing: {trigger.puzzle_id}")
    for condition in rule.conditions:
        _check_condition(rule.rule_id, condition, known_ids, item_ids, entity_ids, puzzle_ids, report)
    _check_effects(rule.effects, known_ids, exit_ids, item_ids, entity_ids, puzzle_ids, quest_ids, ending_ids, report)


def _check_condition(
    owner_id: str,
    condition: RuleCondition,
    known_ids: set[str],
    item_ids: set[str],
    entity_ids: set[str],
    puzzle_ids: set[str],
    report: ValidationReport,
) -> None:
    if condition.item_id and condition.item_id not in item_ids:
        report.errors.append(f"{owner_id} condition references missing item {condition.item_id}")
    if condition.entity_id and condition.entity_id not in entity_ids:
        report.errors.append(f"{owner_id} condition references missing entity {condition.entity_id}")
    if condition.puzzle_id and condition.puzzle_id not in puzzle_ids:
        report.errors.append(f"{owner_id} condition references missing puzzle {condition.puzzle_id}")
    if condition.clue_id and condition.clue_id not in known_ids:
        report.errors.append(f"{owner_id} condition references missing clue {condition.clue_id}")


def _check_effects(
    effects: list[RuleEffect | PuzzleEffect],
    known_ids: set[str],
    exit_ids: set[str],
    item_ids: set[str],
    entity_ids: set[str],
    puzzle_ids: set[str],
    quest_ids: set[str],
    ending_ids: set[str],
    report: ValidationReport,
) -> None:
    for effect in effects:
        target_id = effect.target_id
        if target_id is None:
            continue
        if effect.event_type == "DOOR_UNLOCKED" and target_id not in exit_ids:
            report.errors.append(f"DOOR_UNLOCKED effect targets missing exit {target_id}")
        elif effect.event_type in {"ITEM_ACQUIRED", "ITEM_USED"} and target_id not in item_ids:
            report.errors.append(f"{effect.event_type} effect targets missing item {target_id}")
        elif effect.event_type in {"CONTAINER_OPENED", "CONTAINER_UNLOCKED", "ENTITY_STATE_CHANGED"}:
            if target_id not in entity_ids:
                report.errors.append(f"{effect.event_type} effect targets missing entity {target_id}")
        elif effect.event_type == "PUZZLE_SOLVED" and target_id not in puzzle_ids:
            report.errors.append(f"PUZZLE_SOLVED effect targets missing puzzle {target_id}")
        elif effect.event_type == "QUEST_ADVANCED" and target_id not in quest_ids:
            report.errors.append(f"QUEST_ADVANCED effect targets missing quest {target_id}")
        elif effect.event_type == "ENDING_TRIGGERED" and target_id not in ending_ids:
            report.errors.append(f"ENDING_TRIGGERED effect targets missing ending {target_id}")
        elif target_id not in known_ids:
            report.errors.append(f"{effect.event_type} effect targets missing id {target_id}")


def _check_event_specs(specs: list[str], known_ids: set[str], report: ValidationReport, owner_id: str) -> None:
    for spec in specs:
        _, target_id = spec.split(":", 1)
        if target_id not in known_ids:
            report.errors.append(f"{owner_id} requires event with missing target {target_id}: {spec}")


@dataclass
class _SimState:
    visited_rooms: set[str] = field(default_factory=set)
    inventory: set[str] = field(default_factory=set)
    discovered_clues: set[str] = field(default_factory=set)
    solved_puzzles: set[str] = field(default_factory=set)
    unlocked_exits: set[str] = field(default_factory=set)
    entity_states: dict[str, dict[str, Any]] = field(default_factory=dict)
    event_specs: set[str] = field(default_factory=set)


def _simulate_reachability(world: WorldContract) -> tuple[set[str], set[str]]:
    state = _SimState(visited_rooms={world.starting_room_id})
    rooms = world.room_map()
    entities = world.entity_map()
    items = world.item_map()

    changed = True
    while changed:
        changed = False
        for room_id in list(state.visited_rooms):
            changed |= _add_spec(state, "PLAYER_MOVED", room_id)
            room = rooms[room_id]
            for entity_id in room.entities:
                entity = entities[entity_id]
                if entity.entity_type == "clue" or "clue" in entity.tags:
                    changed |= _add_spec(state, "CLUE_DISCOVERED", entity_id)
                    changed |= _add_to_set(state.discovered_clues, entity_id)
                if entity.entity_type == "container" and not _sim_entity_state(world, state, entity_id).get("locked", False):
                    for item_id in entity.contains:
                        item = items[item_id]
                        if item.portable:
                            changed |= _add_spec(state, "ITEM_ACQUIRED", item_id)
                            changed |= _add_to_set(state.inventory, item_id)
            for item_id in room.items:
                item = items[item_id]
                if item.portable:
                    changed |= _add_spec(state, "ITEM_ACQUIRED", item_id)
                    changed |= _add_to_set(state.inventory, item_id)

            for puzzle in world.puzzles:
                if puzzle.location_id != room_id or puzzle.puzzle_id in state.solved_puzzles:
                    continue
                if not set(puzzle.required_items).issubset(state.inventory):
                    continue
                if not set(puzzle.required_clues).issubset(state.discovered_clues):
                    continue
                if puzzle.solution_item_id and puzzle.solution_item_id not in state.inventory:
                    continue
                changed |= _add_spec(state, "PUZZLE_SOLVED", puzzle.puzzle_id)
                changed |= _add_to_set(state.solved_puzzles, puzzle.puzzle_id)
                for effect in puzzle.effects:
                    changed |= _apply_sim_effect(world, state, effect)

            for rule in world.interaction_rules:
                if not _sim_rule_target_available(world, state, rule, room_id):
                    continue
                if not _sim_rule_conditions_met(world, state, rule.conditions, room_id):
                    continue
                for effect in rule.effects:
                    changed |= _apply_sim_effect(world, state, effect)

            for exit_ in room.exits:
                if exit_.locked and exit_.exit_id not in state.unlocked_exits:
                    if not (exit_.required_puzzle_id and exit_.required_puzzle_id in state.solved_puzzles):
                        continue
                changed |= _add_to_set(state.visited_rooms, exit_.target_room_id)

    return state.visited_rooms, state.event_specs


def _sim_rule_target_available(world: WorldContract, state: _SimState, rule: InteractionRule, room_id: str) -> bool:
    trigger = rule.trigger
    if trigger.item_id and trigger.item_id not in state.inventory:
        return False
    if trigger.target_id is None:
        return True
    room = world.room_map()[room_id]
    available = set(room.entities + room.items + room.npcs)
    return trigger.target_id in available


def _sim_rule_conditions_met(
    world: WorldContract,
    state: _SimState,
    conditions: list[RuleCondition],
    room_id: str,
) -> bool:
    for condition in conditions:
        if condition.condition_type == "inventory_contains" and condition.item_id not in state.inventory:
            return False
        if condition.condition_type == "current_room_is" and condition.room_id != room_id:
            return False
        if condition.condition_type == "entity_state_equals":
            if condition.entity_id is None or condition.key is None:
                return False
            if _sim_entity_state(world, state, condition.entity_id).get(condition.key) != condition.value:
                return False
        if condition.condition_type == "puzzle_solved" and condition.puzzle_id not in state.solved_puzzles:
            return False
        if condition.condition_type == "puzzle_unsolved" and condition.puzzle_id in state.solved_puzzles:
            return False
        if condition.condition_type == "clue_discovered" and condition.clue_id not in state.discovered_clues:
            return False
        if condition.condition_type == "event_exists":
            if condition.event_type is None:
                return False
            spec = f"{condition.event_type}:{condition.target_id}" if condition.target_id else None
            if spec and spec not in state.event_specs:
                return False
    return True


def _sim_entity_state(world: WorldContract, state: _SimState, entity_id: str) -> dict[str, Any]:
    merged = dict(world.entity_map()[entity_id].state)
    merged.update(state.entity_states.get(entity_id, {}))
    return merged


def _apply_sim_effect(world: WorldContract, state: _SimState, effect: RuleEffect | PuzzleEffect) -> bool:
    changed = False
    if effect.target_id:
        changed |= _add_spec(state, effect.event_type, effect.target_id)
    if effect.event_type == "ITEM_ACQUIRED" and effect.target_id:
        item = world.item_map()[effect.target_id]
        if item.portable:
            changed |= _add_to_set(state.inventory, effect.target_id)
    elif effect.event_type == "DOOR_UNLOCKED" and effect.target_id:
        changed |= _add_to_set(state.unlocked_exits, effect.target_id)
    elif effect.event_type == "PUZZLE_SOLVED" and effect.target_id:
        changed |= _add_to_set(state.solved_puzzles, effect.target_id)
    elif effect.event_type == "CLUE_DISCOVERED" and effect.target_id:
        changed |= _add_to_set(state.discovered_clues, effect.target_id)
    elif effect.event_type == "CONTAINER_UNLOCKED" and effect.target_id:
        previous = _sim_entity_state(world, state, effect.target_id).get("locked")
        state.entity_states.setdefault(effect.target_id, {})["locked"] = False
        changed |= previous is not False
    elif effect.event_type == "ENTITY_STATE_CHANGED" and effect.target_id:
        key = effect.payload.get("key")
        if isinstance(key, str):
            previous = _sim_entity_state(world, state, effect.target_id).get(key)
            state.entity_states.setdefault(effect.target_id, {})[key] = effect.payload.get("value")
            changed |= previous != effect.payload.get("value")
    return changed


def _add_spec(state: _SimState, event_type: str, target_id: str) -> bool:
    return _add_to_set(state.event_specs, f"{event_type}:{target_id}")


def _add_to_set(values: set[str], value: str) -> bool:
    previous_len = len(values)
    values.add(value)
    return len(values) != previous_len
