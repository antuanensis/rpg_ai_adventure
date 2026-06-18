from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from backend.models.generation import DialogueTurnProposal, NarrativeResponse, VisualProposalArtifact, WorldPatchProposal
from backend.models.schemas import Event, WorldContract


ALLOWED_PATCH_EVENT_TYPES = {
    "CLUE_DISCOVERED",
    "ENTITY_STATE_CHANGED",
    "LORE_DISCOVERED",
    "NPC_STATE_CHANGED",
    "QUEST_ADVANCED",
    "THREAT_STATE_CHANGED",
}


@dataclass
class ProposalValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def validate_world_patch_proposal(
    world: WorldContract,
    events: Iterable[Event],
    proposal: WorldPatchProposal,
) -> ProposalValidationReport:
    report = ProposalValidationReport()
    if proposal.world_id != world.world_id:
        report.errors.append(f"{proposal.proposal_id} targets world {proposal.world_id}, expected {world.world_id}")

    known_ids = world.known_target_ids()
    event_specs = {spec for event in events if (spec := event.dependency_spec())}
    for required_spec in proposal.required_event_specs:
        if required_spec not in event_specs:
            report.errors.append(f"{proposal.proposal_id} requires missing event {required_spec}")

    for operation in proposal.operations:
        actual_kind = _target_kind(world, operation.anchor_id)
        if actual_kind is None:
            report.errors.append(f"{proposal.proposal_id}.{operation.operation_type} anchors missing id {operation.anchor_id}")
        elif actual_kind != operation.target_kind:
            report.errors.append(
                f"{proposal.proposal_id}.{operation.operation_type} expected {operation.anchor_id} "
                f"to be {operation.target_kind}, got {actual_kind}"
            )

        if operation.new_id and operation.new_id in known_ids:
            report.errors.append(f"{proposal.proposal_id}.{operation.operation_type} reuses existing id {operation.new_id}")

        if operation.proposed_event_type and operation.proposed_event_type not in ALLOWED_PATCH_EVENT_TYPES:
            report.errors.append(
                f"{proposal.proposal_id}.{operation.operation_type} proposes disallowed event "
                f"{operation.proposed_event_type}"
            )

        if operation.proposed_event_target_id:
            allowed_new_target = operation.new_id and operation.proposed_event_target_id == operation.new_id
            if operation.proposed_event_target_id not in known_ids and not allowed_new_target:
                report.errors.append(
                    f"{proposal.proposal_id}.{operation.operation_type} proposes event for missing target "
                    f"{operation.proposed_event_target_id}"
                )
    return report


def validate_narrative_response(
    world: WorldContract,
    events: Iterable[Event],
    response: NarrativeResponse,
) -> ProposalValidationReport:
    report = _validate_common_response_ids(world, response.world_id, response.response_id, response.referenced_ids)
    for patch in response.proposed_patches:
        _merge_report(report, validate_world_patch_proposal(world, events, patch))
    return report


def validate_dialogue_turn_proposal(
    world: WorldContract,
    events: Iterable[Event],
    proposal: DialogueTurnProposal,
) -> ProposalValidationReport:
    report = _validate_common_response_ids(world, proposal.world_id, proposal.dialogue_id, proposal.referenced_ids)
    if proposal.npc_id not in world.npc_map():
        report.errors.append(f"{proposal.dialogue_id} references missing NPC {proposal.npc_id}")
    for patch in proposal.proposed_patches:
        _merge_report(report, validate_world_patch_proposal(world, events, patch))
    return report


def validate_visual_proposal_artifact(
    world: WorldContract,
    artifact: VisualProposalArtifact,
) -> ProposalValidationReport:
    report = ProposalValidationReport()
    if artifact.request.world_id != world.world_id:
        report.errors.append(
            f"{artifact.artifact_id} targets world {artifact.request.world_id}, expected {world.world_id}"
        )

    for target in artifact.targets:
        actual_kind = _target_kind(world, target.target_id)
        if actual_kind is None:
            report.errors.append(f"{artifact.artifact_id} visual target references missing id {target.target_id}")
        elif actual_kind != target.target_kind:
            report.errors.append(
                f"{artifact.artifact_id} visual target expected {target.target_id} "
                f"to be {target.target_kind}, got {actual_kind}"
            )

        hotspot_ids = [hotspot.hotspot_id for hotspot in target.hotspots]
        duplicates = sorted({hotspot_id for hotspot_id in hotspot_ids if hotspot_ids.count(hotspot_id) > 1})
        for duplicate in duplicates:
            report.errors.append(f"{artifact.artifact_id}.{target.target_id} duplicate hotspot id {duplicate}")

        for hotspot in target.hotspots:
            actual_hotspot_kind = _target_kind(world, hotspot.target_id)
            if actual_hotspot_kind is None:
                report.errors.append(
                    f"{artifact.artifact_id}.{target.target_id} hotspot references missing id {hotspot.target_id}"
                )
            elif actual_hotspot_kind != hotspot.target_kind:
                report.errors.append(
                    f"{artifact.artifact_id}.{target.target_id} hotspot expected {hotspot.target_id} "
                    f"to be {hotspot.target_kind}, got {actual_hotspot_kind}"
                )
    return report


def _validate_common_response_ids(
    world: WorldContract,
    world_id: str,
    owner_id: str,
    referenced_ids: list[str],
) -> ProposalValidationReport:
    report = ProposalValidationReport()
    if world_id != world.world_id:
        report.errors.append(f"{owner_id} targets world {world_id}, expected {world.world_id}")
    known_ids = world.known_target_ids()
    for target_id in referenced_ids:
        if target_id not in known_ids:
            report.errors.append(f"{owner_id} references missing id {target_id}")
    return report


def _merge_report(report: ProposalValidationReport, other: ProposalValidationReport) -> None:
    report.errors.extend(other.errors)
    report.warnings.extend(other.warnings)


def _target_kind(world: WorldContract, target_id: str) -> str | None:
    if target_id == world.world_id:
        return "world"
    if target_id in world.room_map():
        return "room"
    if target_id in {exit_.exit_id for room in world.rooms for exit_ in room.exits}:
        return "exit"
    if target_id in world.entity_map():
        return "entity"
    if target_id in world.item_map():
        return "item"
    if target_id in world.npc_map():
        return "npc"
    if target_id in world.puzzle_map():
        return "puzzle"
    if target_id in world.quest_map():
        return "quest"
    if target_id in world.ending_map():
        return "ending"
    return None
