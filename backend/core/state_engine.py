from __future__ import annotations

from copy import deepcopy

from backend.models.schemas import (
    Entity,
    Event,
    GameSession,
    Item,
    NPC,
    PlayerState,
    Room,
    RoomExit,
    WorldContract,
)


def _append_unique(values: list[str], value: str | None) -> None:
    if value is not None and value not in values:
        values.append(value)


class StateEngine:
    """Rebuilds present-tense state from an initial session and event log."""

    def __init__(self, world: WorldContract) -> None:
        self.world = world
        self.rooms = world.room_map()
        self.entities = world.entity_map()
        self.items = world.item_map()
        self.npcs = world.npc_map()
        self.puzzles = world.puzzle_map()
        self.quests = world.quest_map()

    def rebuild(self, session: GameSession, events: list[Event]) -> PlayerState:
        state = PlayerState(current_room_id=session.starting_room_id)
        for event in events:
            self.apply_event(state, event)
        state.event_count = len(events)
        return state

    def apply_event(self, state: PlayerState, event: Event) -> None:
        if event.event_type == "PLAYER_MOVED":
            if event.target_id is not None:
                state.current_room_id = event.target_id
        elif event.event_type == "ITEM_ACQUIRED":
            _append_unique(state.inventory, event.target_id)
        elif event.event_type == "CONTAINER_OPENED":
            _append_unique(state.opened_containers, event.target_id)
        elif event.event_type == "CONTAINER_UNLOCKED":
            if event.target_id is not None:
                state.entity_states.setdefault(event.target_id, {})["locked"] = False
        elif event.event_type == "DOOR_UNLOCKED":
            _append_unique(state.unlocked_exits, event.target_id)
        elif event.event_type == "CLUE_DISCOVERED":
            _append_unique(state.discovered_clues, event.target_id)
        elif event.event_type == "PUZZLE_SOLVED":
            _append_unique(state.solved_puzzles, event.target_id)
        elif event.event_type == "NPC_SPOKEN_TO":
            _append_unique(state.spoken_npcs, event.target_id)
        elif event.event_type == "ENTITY_STATE_CHANGED":
            entity_id = event.target_id
            key = event.payload.get("key")
            if entity_id is not None and isinstance(key, str):
                state.entity_states.setdefault(entity_id, {})[key] = event.payload.get("value")
        elif event.event_type == "QUEST_ADVANCED":
            if event.payload.get("status") == "completed":
                _append_unique(state.completed_quests, event.target_id)
        elif event.event_type == "ENDING_TRIGGERED":
            _append_unique(state.triggered_endings, event.target_id)
            state.status = "completed"

    def event_specs(self, events: list[Event]) -> set[str]:
        return {spec for event in events if (spec := event.dependency_spec())}

    def current_room(self, state: PlayerState) -> Room:
        return self.rooms[state.current_room_id]

    def entity_state(self, entity_id: str, state: PlayerState) -> dict:
        entity = self.entities[entity_id]
        merged = deepcopy(entity.state)
        merged.update(state.entity_states.get(entity_id, {}))
        return merged

    def visible_entity_ids(self, state: PlayerState) -> list[str]:
        room = self.current_room(state)
        visible: list[str] = []
        for entity_id in room.entities:
            entity = self.entities[entity_id]
            merged_state = self.entity_state(entity_id, state)
            if entity.visible or merged_state.get("visible") is True:
                visible.append(entity_id)
        return visible

    def visible_item_ids(self, state: PlayerState) -> list[str]:
        room = self.current_room(state)
        visible: list[str] = []
        for item_id in room.items:
            if self._item_is_visible_here(item_id, state):
                visible.append(item_id)
        for entity_id in self.visible_entity_ids(state):
            entity = self.entities[entity_id]
            if entity.entity_type != "container":
                continue
            entity_state = self.entity_state(entity_id, state)
            if entity_id not in state.opened_containers or entity_state.get("locked", False):
                continue
            for item_id in entity.contains:
                if self._item_is_visible_here(item_id, state, container_id=entity_id):
                    visible.append(item_id)
        return visible

    def visible_npc_ids(self, state: PlayerState) -> list[str]:
        room = self.current_room(state)
        return [
            npc_id
            for npc_id in room.npcs
            if self.npcs[npc_id].alive or self.world.allow_dead_npc_dialogue
        ]

    def visible_entities(self, state: PlayerState) -> list[Entity]:
        return [self.entities[entity_id] for entity_id in self.visible_entity_ids(state)]

    def visible_items(self, state: PlayerState) -> list[Item]:
        return [self.items[item_id] for item_id in self.visible_item_ids(state)]

    def visible_npcs(self, state: PlayerState) -> list[NPC]:
        return [self.npcs[npc_id] for npc_id in self.visible_npc_ids(state)]

    def item_is_accessible_to_take(self, item_id: str, state: PlayerState) -> bool:
        return item_id in self.visible_item_ids(state) and item_id not in state.inventory

    def target_is_visible(self, target_id: str, state: PlayerState) -> bool:
        return (
            target_id in self.visible_entity_ids(state)
            or target_id in self.visible_item_ids(state)
            or target_id in self.visible_npc_ids(state)
        )

    def target_is_known_here_or_carried(self, target_id: str, state: PlayerState) -> bool:
        return self.target_is_visible(target_id, state) or target_id in state.inventory

    def exit_for_direction(self, state: PlayerState, direction: str) -> RoomExit | None:
        return self.current_room(state).exit_for_direction(direction)

    def exit_is_unlocked(self, exit_: RoomExit, state: PlayerState) -> bool:
        if not exit_.locked:
            return True
        if exit_.exit_id in state.unlocked_exits:
            return True
        if exit_.required_puzzle_id and exit_.required_puzzle_id in state.solved_puzzles:
            return True
        return False

    def _item_is_visible_here(
        self,
        item_id: str,
        state: PlayerState,
        container_id: str | None = None,
    ) -> bool:
        item = self.items[item_id]
        if item_id in state.inventory or not item.visible:
            return False
        if container_id is not None:
            return item.location_id in {container_id, None} and item_id in self.entities[container_id].contains
        return item.location_id == state.current_room_id
