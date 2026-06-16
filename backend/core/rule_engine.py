from __future__ import annotations

from backend.core.event_log import EventLog
from backend.core.state_engine import StateEngine
from backend.models.schemas import (
    ActionRequest,
    ActionResult,
    AvailableAction,
    Event,
    GameSession,
    InteractionRule,
    Puzzle,
    PlayerState,
    RuleCondition,
    RuleEffect,
    WorldContract,
)


class ActionRejected(Exception):
    """Raised internally when a deterministic rule rejects an action."""


def create_new_session(world: WorldContract, game_id: str = "game_001", seed: int = 0) -> GameSession:
    return GameSession(
        game_id=game_id,
        world_id=world.world_id,
        seed=seed,
        starting_room_id=world.starting_room_id,
    )


class RuleEngine:
    """Deterministic command resolver that commits validated events."""

    def __init__(
        self,
        world: WorldContract,
        session: GameSession | None = None,
        event_log: EventLog | None = None,
    ) -> None:
        self.world = world
        self.session = session or create_new_session(world)
        self.event_log = event_log or EventLog(self.session.game_id)
        self.state_engine = StateEngine(world)

    @property
    def state(self):
        return self.state_engine.rebuild(self.session, self.event_log.events)

    def handle(self, request: ActionRequest) -> ActionResult:
        before_count = len(self.event_log.events)
        state = self.state
        if state.status != "active" and request.action_type not in {"look", "inventory", "debug"}:
            return self._result(False, "The adventure is already complete.", before_count)

        handlers = {
            "look": self._look,
            "move": self._move,
            "inspect": self._inspect,
            "open": self._open,
            "take": self._take,
            "use_item_on": self._use_item_on,
            "solve_puzzle": self._solve_puzzle,
            "talk": self._talk,
            "inventory": self._inventory,
            "finish": self._finish,
            "debug": self._debug,
        }
        handler = handlers[request.action_type]
        try:
            message = handler(request)
        except ActionRejected as exc:
            return self._result(False, str(exc), before_count)
        return self._result(True, message, before_count)

    def _result(self, success: bool, message: str, before_count: int) -> ActionResult:
        events = self.event_log.events[before_count:]
        player_state = self.state_engine.rebuild(self.session, self.event_log.events)
        return ActionResult(
            success=success,
            message=message,
            events=events,
            player_state=player_state,
            available_actions=self.available_actions(player_state),
        )

    def _fail(self, message: str, before_count: int) -> ActionResult:
        raise ActionRejected(message)

    def _look(self, request: ActionRequest) -> str:
        return self.describe_current_room()

    def _move(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        direction = request.direction
        if not direction:
            return self._fail("Move where?", before).message
        state = self.state
        exit_ = self.state_engine.exit_for_direction(state, direction)
        if exit_ is None:
            return self._fail(f"There is no exit {direction}.", before).message
        if not self.state_engine.exit_is_unlocked(exit_, state):
            detail = " It needs another solution."
            if exit_.required_item_id:
                item = self.state_engine.items[exit_.required_item_id]
                detail = f" It looks like {item.name} might open it."
            if exit_.required_puzzle_id:
                puzzle = self.state_engine.puzzles[exit_.required_puzzle_id]
                detail = f" It is bound to {puzzle.name}."
            return self._fail(f"The way {direction} is locked.{detail}", before).message

        previous_room_id = state.current_room_id
        target_room = self.state_engine.rooms[exit_.target_room_id]
        self.event_log.append(
            "PLAYER_MOVED",
            actor_id=request.actor_id,
            target_id=target_room.room_id,
            payload={"from_room_id": previous_room_id, "direction": direction, "exit_id": exit_.exit_id},
            narration=f"You move {direction} into {target_room.name}.",
        )
        return f"You move {direction} into {target_room.name}."

    def _inspect(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        target_id = request.target_id
        if target_id is None:
            return self.describe_current_room()
        state = self.state
        if not self.state_engine.target_is_known_here_or_carried(target_id, state):
            return self._fail(f"{target_id} is not visible here.", before).message

        description = self._describe_target(target_id)
        self.event_log.append(
            "ENTITY_INSPECTED",
            actor_id=request.actor_id,
            target_id=target_id,
            narration=description,
        )

        clue_id = self._clue_id_for_target(target_id)
        if clue_id and clue_id not in state.discovered_clues:
            self.event_log.append(
                "CLUE_DISCOVERED",
                actor_id=request.actor_id,
                target_id=clue_id,
                payload={"source_id": target_id},
                narration="A useful clue settles into place.",
            )
            description = f"{description}\n\nClue discovered: {clue_id}."
        return description

    def _open(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        target_id = request.target_id
        if target_id is None:
            return self._fail("Open what?", before).message
        state = self.state
        if target_id not in self.state_engine.visible_entity_ids(state):
            return self._fail(f"{target_id} is not visible here.", before).message
        entity = self.state_engine.entities[target_id]
        if entity.entity_type != "container":
            return self._fail(f"{entity.name} is not a container.", before).message
        entity_state = self.state_engine.entity_state(target_id, state)
        if entity_state.get("locked", False):
            return self._fail(f"{entity.name} is locked.", before).message
        if target_id in state.opened_containers:
            return f"{entity.name} is already open."

        self.event_log.append(
            "CONTAINER_OPENED",
            actor_id=request.actor_id,
            target_id=target_id,
            narration=f"You open {entity.name}.",
        )
        contents = [self.state_engine.items[item_id].name for item_id in entity.contains]
        if contents:
            return f"You open {entity.name}. Inside: {', '.join(contents)}."
        return f"You open {entity.name}. It is empty."

    def _take(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        target_id = request.target_id
        if target_id is None:
            return self._fail("Take what?", before).message
        state = self.state
        if target_id in self.state_engine.entities:
            entity = self.state_engine.entities[target_id]
            return self._fail(f"{entity.name} is not an inventory item.", before).message
        if target_id not in self.state_engine.items:
            return self._fail(f"Unknown item: {target_id}.", before).message
        item = self.state_engine.items[target_id]
        if target_id in state.inventory:
            return f"You already carry {item.name}."
        if not self.state_engine.item_is_accessible_to_take(target_id, state):
            return self._fail(f"{item.name} is not reachable here.", before).message
        if not item.portable:
            return self._fail(f"{item.name} cannot be carried.", before).message

        self.event_log.append(
            "ITEM_ACQUIRED",
            actor_id=request.actor_id,
            target_id=target_id,
            payload={"previous_location_id": item.location_id},
            narration=f"You take {item.name}.",
        )
        return f"You take {item.name}."

    def _use_item_on(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        if request.item_id is None or request.target_id is None:
            return self._fail("Use which item on which target?", before).message
        state = self.state
        if request.item_id not in state.inventory:
            return self._fail(f"You do not carry {request.item_id}.", before).message
        if not self.state_engine.target_is_visible(request.target_id, state):
            return self._fail(f"{request.target_id} is not visible here.", before).message

        matching_rules = [rule for rule in self.world.interaction_rules if self._rule_matches(rule, request)]
        if not matching_rules:
            item = self.state_engine.items[request.item_id]
            target_name = self._target_name(request.target_id)
            return self._fail(f"{item.name} has no useful effect on {target_name}.", before).message

        for rule in matching_rules:
            if not self._conditions_met(rule.conditions):
                continue
            for effect in rule.effects:
                self._append_effect(effect, request.actor_id)
            return rule.narration or "The interaction takes effect."

        return self._fail("The conditions are not right for that interaction.", before).message

    def _solve_puzzle(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        puzzle_id = request.puzzle_id or request.target_id
        if puzzle_id is None:
            return self._fail("Solve which puzzle?", before).message
        if puzzle_id not in self.state_engine.puzzles:
            return self._fail(f"Unknown puzzle: {puzzle_id}.", before).message
        puzzle = self.state_engine.puzzles[puzzle_id]
        state = self.state
        if state.current_room_id != puzzle.location_id:
            return self._fail(f"{puzzle.name} is not here.", before).message
        if puzzle_id in state.solved_puzzles:
            return f"{puzzle.name} is already solved."
        missing_items = [item_id for item_id in puzzle.required_items if item_id not in state.inventory]
        if missing_items:
            return self._fail(f"Missing required item(s): {', '.join(missing_items)}.", before).message
        missing_clues = [clue_id for clue_id in puzzle.required_clues if clue_id not in state.discovered_clues]
        if missing_clues:
            return self._fail(f"Missing clue(s): {', '.join(missing_clues)}.", before).message
        if puzzle.solution_item_id and puzzle.solution_item_id not in state.inventory:
            return self._fail(f"{puzzle.name} needs {puzzle.solution_item_id}.", before).message
        if puzzle.solution_answer and self._normalize(request.answer) != self._normalize(puzzle.solution_answer):
            return self._fail("That answer does not solve the puzzle.", before).message

        self.event_log.append(
            "PUZZLE_SOLVED",
            actor_id=request.actor_id,
            target_id=puzzle_id,
            narration=f"You solve {puzzle.name}.",
        )
        for effect in puzzle.effects:
            self._append_effect(effect, request.actor_id)
        return f"You solve {puzzle.name}."

    def _talk(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        target_id = request.target_id
        if target_id is None:
            return self._fail("Talk to whom?", before).message
        state = self.state
        if target_id not in self.state_engine.visible_npc_ids(state):
            return self._fail(f"{target_id} is not here or cannot speak.", before).message
        npc = self.state_engine.npcs[target_id]
        if not npc.alive and not self.world.allow_dead_npc_dialogue:
            return self._fail(f"{npc.name} cannot speak.", before).message
        line_index = 1 if target_id in state.spoken_npcs and len(npc.dialogue) > 1 else 0
        line = npc.dialogue[line_index] if npc.dialogue else f"{npc.name} has nothing to say."
        self.event_log.append(
            "NPC_SPOKEN_TO",
            actor_id=request.actor_id,
            target_id=target_id,
            narration=line,
        )
        return f"{npc.name}: {line}"

    def _inventory(self, request: ActionRequest) -> str:
        return self.describe_inventory()

    def _finish(self, request: ActionRequest) -> str:
        before = len(self.event_log.events)
        state = self.state
        if not self.world.quests:
            return self._fail("There is no quest to complete.", before).message
        quest = self.world.quests[0]
        ending = next((candidate for candidate in self.world.endings if candidate.quest_id == quest.goal_id), None)
        if ending is None:
            return self._fail(f"No ending is attached to {quest.goal_id}.", before).message
        if state.current_room_id != quest.ending_trigger.room_id:
            return self._fail("This is not the place where the adventure can end.", before).message
        if quest.ending_trigger.target_id and not self.state_engine.target_is_visible(
            quest.ending_trigger.target_id, state
        ):
            return self._fail("The ending trigger is not visible here.", before).message
        event_specs = self.event_log.dependency_specs()
        missing = sorted(set(quest.required_events + ending.required_events) - event_specs)
        if missing:
            return self._fail(f"The ending is not ready. Missing: {', '.join(missing)}.", before).message

        self.event_log.append(
            "ENDING_TRIGGERED",
            actor_id=request.actor_id,
            target_id=ending.ending_id,
            payload={"quest_id": quest.goal_id},
            narration=ending.description,
        )
        self.event_log.append(
            "QUEST_ADVANCED",
            actor_id=request.actor_id,
            target_id=quest.goal_id,
            payload={"status": "completed", "ending_id": ending.ending_id},
            narration=f"{quest.goal_id} completed.",
        )
        return ending.description

    def _debug(self, request: ActionRequest) -> str:
        return self.describe_debug_state()

    def _rule_matches(self, rule: InteractionRule, request: ActionRequest) -> bool:
        trigger = rule.trigger
        if trigger.action_type != request.action_type:
            return False
        if trigger.item_id is not None and trigger.item_id != request.item_id:
            return False
        if trigger.target_id is not None and trigger.target_id != request.target_id:
            return False
        if trigger.puzzle_id is not None and trigger.puzzle_id != request.puzzle_id:
            return False
        return True

    def _conditions_met(self, conditions: list[RuleCondition]) -> bool:
        state = self.state
        for condition in conditions:
            if condition.condition_type == "inventory_contains":
                if condition.item_id not in state.inventory:
                    return False
            elif condition.condition_type == "current_room_is":
                if condition.room_id != state.current_room_id:
                    return False
            elif condition.condition_type == "entity_state_equals":
                if condition.entity_id is None or condition.key is None:
                    return False
                if self.state_engine.entity_state(condition.entity_id, state).get(condition.key) != condition.value:
                    return False
            elif condition.condition_type == "puzzle_solved":
                if condition.puzzle_id not in state.solved_puzzles:
                    return False
            elif condition.condition_type == "puzzle_unsolved":
                if condition.puzzle_id in state.solved_puzzles:
                    return False
            elif condition.condition_type == "clue_discovered":
                if condition.clue_id not in state.discovered_clues:
                    return False
            elif condition.condition_type == "event_exists":
                if condition.event_type is None:
                    return False
                if not self.event_log.has_event(condition.event_type, condition.target_id):
                    return False
        return True

    def _append_effect(self, effect: RuleEffect, actor_id: str) -> Event:
        if effect.event_type == "ITEM_ACQUIRED" and effect.target_id is not None:
            item = self.state_engine.items[effect.target_id]
            if not item.portable:
                raise ValueError(f"rule attempted to acquire non-portable item {item.item_id}")
        return self.event_log.append(
            effect.event_type,
            actor_id=actor_id,
            target_id=effect.target_id,
            payload=effect.payload,
            narration=effect.narration,
        )

    def describe_current_room(self) -> str:
        state = self.state
        room = self.state_engine.current_room(state)
        lines = [f"{room.name}", room.description]
        exits = ", ".join(exit_.direction for exit_ in room.exits) or "none"
        lines.append(f"Exits: {exits}.")
        entities = [entity.name for entity in self.state_engine.visible_entities(state)]
        items = [item.name for item in self.state_engine.visible_items(state)]
        npcs = [npc.name for npc in self.state_engine.visible_npcs(state)]
        if entities:
            lines.append(f"Visible: {', '.join(entities)}.")
        if items:
            lines.append(f"Items: {', '.join(items)}.")
        if npcs:
            lines.append(f"People: {', '.join(npcs)}.")
        return "\n".join(lines)

    def describe_inventory(self) -> str:
        state = self.state
        if not state.inventory:
            return "Inventory is empty."
        names = [self.state_engine.items[item_id].name for item_id in state.inventory]
        return "Inventory: " + ", ".join(names) + "."

    def describe_debug_state(self) -> str:
        state = self.state
        lines = [
            "State:",
            f"room={state.current_room_id}",
            f"inventory={state.inventory}",
            f"opened_containers={state.opened_containers}",
            f"unlocked_exits={state.unlocked_exits}",
            f"discovered_clues={state.discovered_clues}",
            f"solved_puzzles={state.solved_puzzles}",
            f"completed_quests={state.completed_quests}",
            f"triggered_endings={state.triggered_endings}",
            f"events={state.event_count}",
        ]
        lines.append("")
        lines.append("Event log:")
        events = self.event_log.events
        if events:
            for event in events:
                target = event.target_id or "-"
                payload = f" payload={event.payload}" if event.payload else ""
                lines.append(f"- {event.event_id} {event.event_type} target={target}{payload}")
        else:
            lines.append("- none")

        lines.append("")
        lines.append("Puzzle state:")
        if self.world.puzzles:
            for puzzle in self.world.puzzles:
                if puzzle.puzzle_id in state.solved_puzzles:
                    status = "solved"
                elif puzzle.location_id == state.current_room_id:
                    status = "available"
                else:
                    status = "unsolved"
                lines.append(f"- {puzzle.puzzle_id} status={status} location={puzzle.location_id}")
        else:
            lines.append("- none")

        lines.append("")
        lines.append("Quest state:")
        if self.world.quests:
            event_specs = self.event_log.dependency_specs()
            for quest in self.world.quests:
                ending = next((candidate for candidate in self.world.endings if candidate.quest_id == quest.goal_id), None)
                required_events = set(quest.required_events)
                if ending:
                    required_events.update(ending.required_events)
                missing = sorted(required_events - event_specs)
                if quest.goal_id in state.completed_quests:
                    status = "completed"
                elif not missing and state.current_room_id == quest.ending_trigger.room_id:
                    status = "ready"
                else:
                    status = "blocked"
                lines.append(f"- {quest.goal_id} status={status} missing={missing}")
        else:
            lines.append("- none")

        lines.append("")
        lines.append("Available actions:")
        for action in self.available_actions(state):
            lines.append(f"- {action.command} ({action.action_type})")
        return "\n".join(lines)

    def available_actions(self, state: PlayerState | None = None) -> list[AvailableAction]:
        state = state or self.state
        if state.status != "active":
            return [
                AvailableAction(action_type="look", label="Look around", command="look"),
                AvailableAction(action_type="inventory", label="View inventory", command="inventory"),
                AvailableAction(action_type="debug", label="Inspect debug state", command="debug"),
            ]

        actions = [
            AvailableAction(action_type="look", label="Look around", command="look"),
            AvailableAction(action_type="inventory", label="View inventory", command="inventory"),
            AvailableAction(action_type="debug", label="Inspect debug state", command="debug"),
        ]
        room = self.state_engine.current_room(state)
        for exit_ in room.exits:
            label = f"Go {exit_.direction}"
            if not self.state_engine.exit_is_unlocked(exit_, state):
                label = f"{label} (locked)"
            actions.append(
                AvailableAction(
                    action_type="move",
                    label=label,
                    command=f"go {exit_.direction}",
                    direction=exit_.direction,
                )
            )
        for entity in self.state_engine.visible_entities(state):
            actions.append(
                AvailableAction(
                    action_type="inspect",
                    label=f"Inspect {entity.name}",
                    command=f"inspect {entity.name}",
                    target_id=entity.entity_id,
                )
            )
            if entity.entity_type == "container":
                actions.append(
                    AvailableAction(
                        action_type="open",
                        label=f"Open {entity.name}",
                        command=f"open {entity.name}",
                        target_id=entity.entity_id,
                    )
                )
            for item_id in state.inventory:
                item = self.state_engine.items[item_id]
                if entity.entity_id in item.usable_on or self._has_matching_rule(item_id, entity.entity_id):
                    actions.append(
                        AvailableAction(
                            action_type="use_item_on",
                            label=f"Use {item.name} on {entity.name}",
                            command=f"use {item.name} on {entity.name}",
                            item_id=item_id,
                            target_id=entity.entity_id,
                        )
                    )
        for item in self.state_engine.visible_items(state):
            actions.append(
                AvailableAction(
                    action_type="inspect",
                    label=f"Inspect {item.name}",
                    command=f"inspect {item.name}",
                    target_id=item.item_id,
                )
            )
            if item.portable and item.item_id not in state.inventory:
                actions.append(
                    AvailableAction(
                        action_type="take",
                        label=f"Take {item.name}",
                        command=f"take {item.name}",
                        target_id=item.item_id,
                    )
                )
        for npc in self.state_engine.visible_npcs(state):
            actions.append(
                AvailableAction(
                    action_type="talk",
                    label=f"Talk to {npc.name}",
                    command=f"talk to {npc.name}",
                    target_id=npc.npc_id,
                )
            )
        for puzzle in self.world.puzzles:
            if puzzle.location_id != state.current_room_id or puzzle.puzzle_id in state.solved_puzzles:
                continue
            actions.append(
                AvailableAction(
                    action_type="solve_puzzle",
                    label=f"Solve {puzzle.name}",
                    command=f"solve {puzzle.name}",
                    puzzle_id=puzzle.puzzle_id,
                    target_id=puzzle.target_id,
                    requires_answer=bool(puzzle.solution_answer),
                )
            )
        if self._ending_ready(state):
            actions.append(AvailableAction(action_type="finish", label="Finish adventure", command="finish"))
        return actions

    def _describe_target(self, target_id: str) -> str:
        if target_id in self.state_engine.entities:
            return self.state_engine.entities[target_id].description
        if target_id in self.state_engine.items:
            return self.state_engine.items[target_id].description
        if target_id in self.state_engine.npcs:
            npc = self.state_engine.npcs[target_id]
            return npc.background or npc.motivation or npc.name
        return target_id

    def _target_name(self, target_id: str) -> str:
        if target_id in self.state_engine.entities:
            return self.state_engine.entities[target_id].name
        if target_id in self.state_engine.items:
            return self.state_engine.items[target_id].name
        if target_id in self.state_engine.npcs:
            return self.state_engine.npcs[target_id].name
        return target_id

    def _has_matching_rule(self, item_id: str, target_id: str) -> bool:
        request = ActionRequest(action_type="use_item_on", item_id=item_id, target_id=target_id)
        return any(self._rule_matches(rule, request) for rule in self.world.interaction_rules)

    def _ending_ready(self, state: PlayerState) -> bool:
        if not self.world.quests:
            return False
        quest = self.world.quests[0]
        ending = next((candidate for candidate in self.world.endings if candidate.quest_id == quest.goal_id), None)
        if ending is None or state.current_room_id != quest.ending_trigger.room_id:
            return False
        if quest.ending_trigger.target_id and not self.state_engine.target_is_visible(quest.ending_trigger.target_id, state):
            return False
        event_specs = self.event_log.dependency_specs()
        return set(quest.required_events + ending.required_events).issubset(event_specs)

    def _clue_id_for_target(self, target_id: str) -> str | None:
        if target_id in self.state_engine.entities:
            entity = self.state_engine.entities[target_id]
            if entity.entity_type == "clue" or "clue" in entity.tags:
                return entity.entity_id
            clue_id = entity.state.get("discovers_clue_id")
            return clue_id if isinstance(clue_id, str) else None
        if target_id in self.state_engine.items:
            item = self.state_engine.items[target_id]
            if "clue" in item.tags:
                return item.item_id
        return None

    def _normalize(self, value: str | None) -> str:
        return (value or "").strip().casefold()
