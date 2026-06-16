from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


StableId = str
EventType = str
ActionType = Literal[
    "look",
    "move",
    "inspect",
    "open",
    "take",
    "use_item_on",
    "solve_puzzle",
    "talk",
    "inventory",
    "finish",
    "debug",
]
SessionStatus = Literal["active", "completed", "failed"]


ID_PATTERN = r"^[a-z][a-z0-9_]*$"
EVENT_TYPE_PATTERN = r"^[A-Z][A-Z0-9_]*$"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RoomExit(StrictModel):
    exit_id: StableId = Field(pattern=ID_PATTERN)
    direction: str = Field(min_length=1)
    target_room_id: StableId = Field(pattern=ID_PATTERN)
    locked: bool = False
    required_item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    required_puzzle_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    description: str = ""


class Room(StrictModel):
    room_id: StableId = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    room_type: str = "interior"
    exits: list[RoomExit] = Field(default_factory=list)
    entities: list[StableId] = Field(default_factory=list)
    items: list[StableId] = Field(default_factory=list)
    npcs: list[StableId] = Field(default_factory=list)
    hidden: bool = False
    extensions: dict[str, Any] = Field(default_factory=dict)

    def exit_for_direction(self, direction: str) -> RoomExit | None:
        normalized = direction.strip().lower()
        for exit_ in self.exits:
            if exit_.direction.lower() == normalized:
                return exit_
        return None


class Entity(StrictModel):
    entity_id: StableId = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1)
    entity_type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    location_id: StableId = Field(pattern=ID_PATTERN)
    visible: bool = True
    portable: bool = False
    tags: list[str] = Field(default_factory=list)
    interactions: list[str] = Field(default_factory=list)
    contains: list[StableId] = Field(default_factory=list)
    state: dict[str, Any] = Field(default_factory=dict)
    extensions: dict[str, Any] = Field(default_factory=dict)


class Item(StrictModel):
    item_id: StableId = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1)
    item_type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    location_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    portable: bool = True
    stackable: bool = False
    durability: int | None = Field(default=None, ge=0)
    tags: list[str] = Field(default_factory=list)
    quest_relevance: str | None = None
    usable_on: list[StableId] = Field(default_factory=list)
    lore: str = ""
    visible: bool = True
    extensions: dict[str, Any] = Field(default_factory=dict)


class NPC(StrictModel):
    npc_id: StableId = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    location_id: StableId = Field(pattern=ID_PATTERN)
    alive: bool = True
    hostile: bool = False
    background: str = ""
    motivation: str = ""
    knowledge: list[str] = Field(default_factory=list)
    secrets: list[str] = Field(default_factory=list)
    dialogue: list[str] = Field(default_factory=list)
    dialogue_style: str = ""
    quest_relevance: str | None = None
    extensions: dict[str, Any] = Field(default_factory=dict)


class PuzzleEffect(StrictModel):
    event_type: EventType = Field(pattern=EVENT_TYPE_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    payload: dict[str, Any] = Field(default_factory=dict)
    narration: str = ""


class Puzzle(StrictModel):
    puzzle_id: StableId = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1)
    puzzle_type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    location_id: StableId = Field(pattern=ID_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    required_items: list[StableId] = Field(default_factory=list)
    required_clues: list[StableId] = Field(default_factory=list)
    solution_answer: str | None = None
    solution_item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    effects: list[PuzzleEffect] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    extensions: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def has_declared_solution(self) -> "Puzzle":
        if not self.solution_answer and not self.solution_item_id:
            raise ValueError("puzzle must declare solution_answer or solution_item_id")
        return self


class EndingTrigger(StrictModel):
    action_type: ActionType
    room_id: StableId = Field(pattern=ID_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)


class QuestGoal(StrictModel):
    goal_id: StableId = Field(pattern=ID_PATTERN)
    description: str = Field(min_length=1)
    required_events: list[str] = Field(default_factory=list)
    ending_trigger: EndingTrigger
    extensions: dict[str, Any] = Field(default_factory=dict)

    @field_validator("required_events")
    @classmethod
    def required_events_are_specs(cls, value: list[str]) -> list[str]:
        for spec in value:
            if ":" not in spec:
                raise ValueError(f"event dependency must be EVENT_TYPE:target_id, got {spec!r}")
            event_type, target_id = spec.split(":", 1)
            if not event_type or not target_id:
                raise ValueError(f"event dependency must be EVENT_TYPE:target_id, got {spec!r}")
        return value


class Ending(StrictModel):
    ending_id: StableId = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    quest_id: StableId = Field(pattern=ID_PATTERN)
    room_id: StableId = Field(pattern=ID_PATTERN)
    required_events: list[str] = Field(default_factory=list)


class RuleTrigger(StrictModel):
    action_type: ActionType
    item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    puzzle_id: StableId | None = Field(default=None, pattern=ID_PATTERN)


class RuleCondition(StrictModel):
    condition_type: Literal[
        "inventory_contains",
        "current_room_is",
        "entity_state_equals",
        "puzzle_solved",
        "puzzle_unsolved",
        "clue_discovered",
        "event_exists",
    ]
    item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    room_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    entity_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    puzzle_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    clue_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    event_type: EventType | None = Field(default=None, pattern=EVENT_TYPE_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    key: str | None = None
    value: Any = None


class RuleEffect(StrictModel):
    event_type: EventType = Field(pattern=EVENT_TYPE_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    payload: dict[str, Any] = Field(default_factory=dict)
    narration: str = ""


class InteractionRule(StrictModel):
    rule_id: StableId = Field(pattern=ID_PATTERN)
    trigger: RuleTrigger
    conditions: list[RuleCondition] = Field(default_factory=list)
    effects: list[RuleEffect] = Field(default_factory=list)
    narration: str = ""


class WorldContract(StrictModel):
    world_id: StableId = Field(pattern=ID_PATTERN)
    title: str = Field(min_length=1)
    genre: str = Field(min_length=1)
    tone: list[str] = Field(default_factory=list)
    rules: list[str] = Field(default_factory=list)
    forbidden_content: list[str] = Field(default_factory=list)
    starting_room_id: StableId = Field(pattern=ID_PATTERN)
    rooms: list[Room] = Field(default_factory=list)
    entities: list[Entity] = Field(default_factory=list)
    items: list[Item] = Field(default_factory=list)
    npcs: list[NPC] = Field(default_factory=list)
    puzzles: list[Puzzle] = Field(default_factory=list)
    quests: list[QuestGoal] = Field(default_factory=list)
    interaction_rules: list[InteractionRule] = Field(default_factory=list)
    endings: list[Ending] = Field(default_factory=list)
    allow_dead_npc_dialogue: bool = False
    extensions: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def ids_are_unique_within_groups(self) -> "WorldContract":
        groups = {
            "rooms": [room.room_id for room in self.rooms],
            "entities": [entity.entity_id for entity in self.entities],
            "items": [item.item_id for item in self.items],
            "npcs": [npc.npc_id for npc in self.npcs],
            "puzzles": [puzzle.puzzle_id for puzzle in self.puzzles],
            "quests": [quest.goal_id for quest in self.quests],
            "rules": [rule.rule_id for rule in self.interaction_rules],
            "endings": [ending.ending_id for ending in self.endings],
        }
        for group_name, ids in groups.items():
            duplicates = sorted({id_ for id_ in ids if ids.count(id_) > 1})
            if duplicates:
                raise ValueError(f"duplicate {group_name} ids: {', '.join(duplicates)}")
        return self

    def room_map(self) -> dict[str, Room]:
        return {room.room_id: room for room in self.rooms}

    def entity_map(self) -> dict[str, Entity]:
        return {entity.entity_id: entity for entity in self.entities}

    def item_map(self) -> dict[str, Item]:
        return {item.item_id: item for item in self.items}

    def npc_map(self) -> dict[str, NPC]:
        return {npc.npc_id: npc for npc in self.npcs}

    def puzzle_map(self) -> dict[str, Puzzle]:
        return {puzzle.puzzle_id: puzzle for puzzle in self.puzzles}

    def quest_map(self) -> dict[str, QuestGoal]:
        return {quest.goal_id: quest for quest in self.quests}

    def ending_map(self) -> dict[str, Ending]:
        return {ending.ending_id: ending for ending in self.endings}

    def known_target_ids(self) -> set[str]:
        ids: set[str] = {self.world_id}
        ids.update(room.room_id for room in self.rooms)
        ids.update(exit_.exit_id for room in self.rooms for exit_ in room.exits)
        ids.update(entity.entity_id for entity in self.entities)
        ids.update(item.item_id for item in self.items)
        ids.update(npc.npc_id for npc in self.npcs)
        ids.update(puzzle.puzzle_id for puzzle in self.puzzles)
        ids.update(quest.goal_id for quest in self.quests)
        ids.update(ending.ending_id for ending in self.endings)
        return ids


class GameSession(StrictModel):
    game_id: StableId = Field(pattern=ID_PATTERN)
    world_id: StableId = Field(pattern=ID_PATTERN)
    seed: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: SessionStatus = "active"
    player_id: StableId = "player"
    starting_room_id: StableId = Field(pattern=ID_PATTERN)


class Event(StrictModel):
    event_id: StableId = Field(pattern=ID_PATTERN)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    game_id: StableId = Field(pattern=ID_PATTERN)
    actor_id: StableId = Field(pattern=ID_PATTERN)
    event_type: EventType = Field(pattern=EVENT_TYPE_PATTERN)
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    payload: dict[str, Any] = Field(default_factory=dict)
    narration: str = ""

    def dependency_spec(self) -> str | None:
        if self.target_id is None:
            return None
        return f"{self.event_type}:{self.target_id}"


class PlayerState(StrictModel):
    current_room_id: StableId = Field(pattern=ID_PATTERN)
    inventory: list[StableId] = Field(default_factory=list)
    opened_containers: list[StableId] = Field(default_factory=list)
    unlocked_exits: list[StableId] = Field(default_factory=list)
    discovered_clues: list[StableId] = Field(default_factory=list)
    solved_puzzles: list[StableId] = Field(default_factory=list)
    spoken_npcs: list[StableId] = Field(default_factory=list)
    completed_quests: list[StableId] = Field(default_factory=list)
    triggered_endings: list[StableId] = Field(default_factory=list)
    entity_states: dict[StableId, dict[str, Any]] = Field(default_factory=dict)
    status: SessionStatus = "active"
    event_count: int = 0


class ActionRequest(StrictModel):
    action_type: ActionType
    actor_id: StableId = "player"
    direction: str | None = None
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    puzzle_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    answer: str | None = None


class AvailableAction(StrictModel):
    action_type: ActionType
    label: str
    command: str
    direction: str | None = None
    target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    item_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    puzzle_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    requires_answer: bool = False


class ActionResult(StrictModel):
    success: bool
    message: str
    events: list[Event] = Field(default_factory=list)
    player_state: PlayerState
    available_actions: list[AvailableAction] = Field(default_factory=list)
