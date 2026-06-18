from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from backend.models.schemas import EVENT_TYPE_PATTERN, ID_PATTERN, EventType, StableId, StrictModel, WorldContract


GenerationStatus = Literal["accepted", "rejected"]
GenerationLayer = Literal["initial_world", "world_patch", "narrative", "dialogue", "prompt_context", "visual"]
WorldGenerationStage = Literal[
    "world_brief",
    "map",
    "cast_and_objects",
    "puzzles_and_quests",
    "rules_and_endings",
    "assembly",
]
PatchOperationType = Literal[
    "add_clue",
    "add_room_detail",
    "add_item_lore",
    "add_dialogue_fact",
    "set_npc_attitude",
    "set_threat_state",
    "add_optional_objective",
]
TargetKind = Literal["world", "room", "exit", "entity", "item", "npc", "puzzle", "quest", "ending"]
VisualTargetKind = Literal["room", "exit", "entity", "item", "npc", "puzzle"]
NarrativePurpose = Literal["room_description", "action_narration", "system_narration"]

WORLD_GENERATION_STAGE_ORDER: tuple[WorldGenerationStage, ...] = (
    "world_brief",
    "map",
    "cast_and_objects",
    "puzzles_and_quests",
    "rules_and_endings",
    "assembly",
)


class GenerationRequest(StrictModel):
    request_id: StableId = Field(pattern=ID_PATTERN)
    seed: int
    genre: str = "gothic_survival_horror"
    room_count: int = Field(default=6, ge=1)
    tone: list[str] = Field(default_factory=list)
    constraints: dict[str, Any] = Field(default_factory=dict)
    prompt: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorldGenerationStagePrompt(StrictModel):
    stage: WorldGenerationStage
    title: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    expected_format: dict[str, Any] = Field(min_length=1)
    depends_on: list[WorldGenerationStage] = Field(default_factory=list)


class WorldGenerationPromptPack(StrictModel):
    request_id: StableId = Field(pattern=ID_PATTERN)
    seed: int
    genre: str = Field(min_length=1)
    room_count: int = Field(ge=1)
    tone: list[str] = Field(default_factory=list)
    prompts: list[WorldGenerationStagePrompt] = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def stages_are_complete_and_ordered(self) -> "WorldGenerationPromptPack":
        stages = [prompt.stage for prompt in self.prompts]
        duplicates = sorted({stage for stage in stages if stages.count(stage) > 1})
        if duplicates:
            raise ValueError(f"duplicate prompt stages: {', '.join(duplicates)}")
        missing = [stage for stage in WORLD_GENERATION_STAGE_ORDER if stage not in stages]
        if missing:
            raise ValueError(f"missing prompt stages: {', '.join(missing)}")
        if tuple(stages) != WORLD_GENERATION_STAGE_ORDER:
            expected = ", ".join(WORLD_GENERATION_STAGE_ORDER)
            actual = ", ".join(stages)
            raise ValueError(f"prompt stages must be ordered as {expected}; got {actual}")
        stage_index = {stage: index for index, stage in enumerate(stages)}
        for prompt in self.prompts:
            for dependency in prompt.depends_on:
                if stage_index[dependency] >= stage_index[prompt.stage]:
                    raise ValueError(f"{prompt.stage} cannot depend on non-earlier stage {dependency}")
        return self


class RawModelOutput(StrictModel):
    model_name: str
    prompt: str
    text: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    seed: int | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ValidationOutcome(StrictModel):
    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    reachable_rooms: list[str] = Field(default_factory=list)
    reachable_event_specs: list[str] = Field(default_factory=list)


class WorldProposal(StrictModel):
    raw_json: dict[str, Any] | None = None
    world: WorldContract | None = None
    parse_errors: list[str] = Field(default_factory=list)

    @property
    def parsed(self) -> bool:
        return self.world is not None


class GenerationAttempt(StrictModel):
    attempt_id: StableId = Field(pattern=ID_PATTERN)
    request: GenerationRequest
    raw_output: RawModelOutput
    proposal: WorldProposal
    validation: ValidationOutcome
    status: GenerationStatus
    artifact_dir: str
    accepted_world_path: str | None = None
    rejected_reason: str | None = None

    @property
    def accepted(self) -> bool:
        return self.status == "accepted"

    def accepted_path(self) -> Path | None:
        return Path(self.accepted_world_path) if self.accepted_world_path else None


class PromptContextPlan(StrictModel):
    plan_id: StableId = Field(pattern=ID_PATTERN)
    world_id: StableId = Field(pattern=ID_PATTERN)
    layer: GenerationLayer
    purpose: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    context_target_ids: list[StableId] = Field(default_factory=list)
    source_event_ids: list[StableId] = Field(default_factory=list)
    instructions: list[str] = Field(default_factory=list)
    model_preferences: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorldPatchOperation(StrictModel):
    operation_type: PatchOperationType
    anchor_id: StableId = Field(pattern=ID_PATTERN)
    target_kind: TargetKind
    new_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    payload: dict[str, Any] = Field(default_factory=dict)
    proposed_event_type: EventType | None = Field(default=None, pattern=EVENT_TYPE_PATTERN)
    proposed_event_target_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    rationale: str = ""

    @model_validator(mode="after")
    def added_content_declares_new_id(self) -> "WorldPatchOperation":
        if self.operation_type in {"add_clue", "add_optional_objective"} and self.new_id is None:
            raise ValueError(f"{self.operation_type} must declare new_id")
        return self


class WorldPatchProposal(StrictModel):
    proposal_id: StableId = Field(pattern=ID_PATTERN)
    world_id: StableId = Field(pattern=ID_PATTERN)
    source_layer: Literal["world_patch", "narrative", "dialogue"] = "world_patch"
    reason: str = Field(min_length=1)
    required_event_specs: list[str] = Field(default_factory=list)
    operations: list[WorldPatchOperation] = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("required_event_specs")
    @classmethod
    def required_events_are_specs(cls, value: list[str]) -> list[str]:
        for spec in value:
            if ":" not in spec:
                raise ValueError(f"event dependency must be EVENT_TYPE:target_id, got {spec!r}")
            event_type, target_id = spec.split(":", 1)
            if not event_type or not target_id:
                raise ValueError(f"event dependency must be EVENT_TYPE:target_id, got {spec!r}")
        return value


class NarrativeResponse(StrictModel):
    response_id: StableId = Field(pattern=ID_PATTERN)
    world_id: StableId = Field(pattern=ID_PATTERN)
    purpose: NarrativePurpose
    text: str = Field(min_length=1)
    referenced_ids: list[StableId] = Field(default_factory=list)
    prompt_plan_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    state_change_summary: str = ""
    proposed_patches: list[WorldPatchProposal] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def state_changes_require_patches(self) -> "NarrativeResponse":
        if self.state_change_summary and not self.proposed_patches:
            raise ValueError("narrative state changes require at least one structured WorldPatchProposal")
        return self


class DialogueTurnProposal(StrictModel):
    dialogue_id: StableId = Field(pattern=ID_PATTERN)
    world_id: StableId = Field(pattern=ID_PATTERN)
    npc_id: StableId = Field(pattern=ID_PATTERN)
    player_utterance: str = ""
    npc_response: str = Field(min_length=1)
    memory_notes: list[str] = Field(default_factory=list)
    referenced_ids: list[StableId] = Field(default_factory=list)
    prompt_plan_id: StableId | None = Field(default=None, pattern=ID_PATTERN)
    state_change_summary: str = ""
    proposed_patches: list[WorldPatchProposal] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def state_changes_require_patches(self) -> "DialogueTurnProposal":
        if self.state_change_summary and not self.proposed_patches:
            raise ValueError("dialogue state changes require at least one structured WorldPatchProposal")
        return self


class VisualGenerationRequest(StrictModel):
    request_id: StableId = Field(pattern=ID_PATTERN)
    world_id: StableId = Field(pattern=ID_PATTERN)
    seed: int
    style: str = Field(min_length=1)
    tone: list[str] = Field(default_factory=list)
    constraints: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class VisualHotspotReference(StrictModel):
    hotspot_id: StableId = Field(pattern=ID_PATTERN)
    target_id: StableId = Field(pattern=ID_PATTERN)
    target_kind: VisualTargetKind
    label: str = Field(min_length=1)
    bounds: dict[str, Any] = Field(default_factory=dict)


class VisualTargetProposal(StrictModel):
    target_id: StableId = Field(pattern=ID_PATTERN)
    target_kind: VisualTargetKind
    prompt: str = Field(min_length=1)
    negative_prompt: str = ""
    hotspots: list[VisualHotspotReference] = Field(default_factory=list)
    model_name: str | None = None
    raw_output: str = ""
    asset_path: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class VisualProposalArtifact(StrictModel):
    artifact_id: StableId = Field(pattern=ID_PATTERN)
    request: VisualGenerationRequest
    targets: list[VisualTargetProposal] = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def target_ids_are_unique(self) -> "VisualProposalArtifact":
        ids = [target.target_id for target in self.targets]
        duplicates = sorted({target_id for target_id in ids if ids.count(target_id) > 1})
        if duplicates:
            raise ValueError(f"duplicate visual target ids: {', '.join(duplicates)}")
        return self
