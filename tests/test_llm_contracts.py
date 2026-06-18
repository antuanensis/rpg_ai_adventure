from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.contract_validators import (
    validate_dialogue_turn_proposal,
    validate_narrative_response,
    validate_visual_proposal_artifact,
    validate_world_patch_proposal,
)
from backend.generation.prompts import build_world_prompt_pack
from backend.models.generation import (
    DialogueTurnProposal,
    GenerationRequest,
    NarrativeResponse,
    PromptContextPlan,
    VisualGenerationRequest,
    VisualHotspotReference,
    VisualProposalArtifact,
    VisualTargetProposal,
    WorldPatchOperation,
    WorldPatchProposal,
)
from backend.models.schemas import Event


def _patch(world_id: str, required_event_specs: list[str] | None = None) -> WorldPatchProposal:
    return WorldPatchProposal(
        proposal_id="proposal_elias_attitude",
        world_id=world_id,
        source_layer="dialogue",
        reason="Elias reacts to the player restoring the bell.",
        required_event_specs=required_event_specs or [],
        operations=[
            WorldPatchOperation(
                operation_type="set_npc_attitude",
                anchor_id="npc_elias_crow",
                target_kind="npc",
                payload={"attitude": "guarded"},
                proposed_event_type="NPC_STATE_CHANGED",
                proposed_event_target_id="npc_elias_crow",
            )
        ],
    )


def test_world_patch_proposal_validates_against_known_ids(world):
    report = validate_world_patch_proposal(world, [], _patch(world.world_id))

    assert report.is_valid, report.errors


def test_world_patch_proposal_rejects_unknown_anchor(world):
    proposal = WorldPatchProposal(
        proposal_id="proposal_missing_anchor",
        world_id=world.world_id,
        reason="Bad patch.",
        operations=[
            WorldPatchOperation(
                operation_type="add_room_detail",
                anchor_id="room_missing",
                target_kind="room",
                payload={"description": "A new shadow gathers."},
            )
        ],
    )

    report = validate_world_patch_proposal(world, [], proposal)

    assert not report.is_valid
    assert any("room_missing" in error for error in report.errors)


def test_world_patch_proposal_checks_required_event_history(world):
    proposal = _patch(world.world_id, required_event_specs=["PUZZLE_SOLVED:puzzle_chapel_bell"])

    missing_report = validate_world_patch_proposal(world, [], proposal)
    assert not missing_report.is_valid
    assert any("PUZZLE_SOLVED:puzzle_chapel_bell" in error for error in missing_report.errors)

    events = [
        Event(
            event_id="event_000001",
            game_id="game_test",
            actor_id="player",
            event_type="PUZZLE_SOLVED",
            target_id="puzzle_chapel_bell",
        )
    ]
    satisfied_report = validate_world_patch_proposal(world, events, proposal)
    assert satisfied_report.is_valid, satisfied_report.errors


def test_world_patch_proposal_rejects_disallowed_event_type(world):
    proposal = WorldPatchProposal(
        proposal_id="proposal_bad_event",
        world_id=world.world_id,
        reason="Bad event authority.",
        operations=[
            WorldPatchOperation(
                operation_type="set_npc_attitude",
                anchor_id="npc_elias_crow",
                target_kind="npc",
                proposed_event_type="PLAYER_MOVED",
                proposed_event_target_id="room_crypt",
            )
        ],
    )

    report = validate_world_patch_proposal(world, [], proposal)

    assert not report.is_valid
    assert any("disallowed event PLAYER_MOVED" in error for error in report.errors)


def test_narrative_state_change_requires_structured_patch(world):
    with pytest.raises(ValidationError, match="state changes require"):
        NarrativeResponse(
            response_id="narrative_bad_state_change",
            world_id=world.world_id,
            purpose="action_narration",
            text="Elias turns against you.",
            referenced_ids=["npc_elias_crow"],
            state_change_summary="Elias becomes hostile.",
        )


def test_narrative_response_with_patch_remains_proposal_data(world):
    response = NarrativeResponse(
        response_id="narrative_elias_reacts",
        world_id=world.world_id,
        purpose="action_narration",
        text="Elias lowers his voice, suddenly wary of the bell's echo.",
        referenced_ids=["npc_elias_crow"],
        state_change_summary="Elias becomes guarded.",
        proposed_patches=[_patch(world.world_id)],
    )

    report = validate_narrative_response(world, [], response)

    assert report.is_valid, report.errors


def test_dialogue_turn_proposal_validates_npc_and_patch(world):
    proposal = DialogueTurnProposal(
        dialogue_id="dialogue_elias_guarded",
        world_id=world.world_id,
        npc_id="npc_elias_crow",
        player_utterance="What did you do to the bell?",
        npc_response="Some repairs must be made by the guilty hand.",
        referenced_ids=["entity_chapel_bell"],
        state_change_summary="Elias becomes guarded.",
        proposed_patches=[_patch(world.world_id)],
    )

    report = validate_dialogue_turn_proposal(world, [], proposal)

    assert report.is_valid, report.errors


def test_generation_artifact_store_writes_prompt_and_narrative_without_save(tmp_path, world):
    store = GenerationArtifactStore(tmp_path)
    plan = PromptContextPlan(
        plan_id="plan_elias_dialogue",
        world_id=world.world_id,
        layer="dialogue",
        purpose="Elias dialogue response",
        prompt="Use known facts about Elias and the chapel bell.",
        context_target_ids=["npc_elias_crow", "entity_chapel_bell"],
    )
    narrative = NarrativeResponse(
        response_id="narrative_elias_line",
        world_id=world.world_id,
        purpose="system_narration",
        text="Elias watches the bell rope sway.",
        referenced_ids=["npc_elias_crow"],
    )

    plan_path = store.write_prompt_context_plan("llm_dialogue_elias", plan)
    narrative_path = store.write_narrative_response("llm_dialogue_elias", narrative)

    assert json.loads(plan_path.read_text(encoding="utf-8"))["plan_id"] == "plan_elias_dialogue"
    assert json.loads(narrative_path.read_text(encoding="utf-8"))["response_id"] == "narrative_elias_line"
    assert not (tmp_path / "llm_dialogue_elias" / "save.json").exists()
    assert not (tmp_path / "llm_dialogue_elias" / "events.json").exists()


def test_generation_artifact_store_writes_world_prompt_pack_without_save(tmp_path):
    store = GenerationArtifactStore(tmp_path)
    prompt_pack = build_world_prompt_pack(
        GenerationRequest(
            request_id="request_prompt_pack",
            seed=123,
            tone=["gothic"],
        )
    )

    prompt_pack_path = store.write_world_generation_prompt_pack("llm_world_prompt_pack", prompt_pack)

    data = json.loads(prompt_pack_path.read_text(encoding="utf-8"))
    assert data["request_id"] == "request_prompt_pack"
    assert data["prompts"][0]["stage"] == "world_brief"
    assert not (tmp_path / "llm_world_prompt_pack" / "save.json").exists()
    assert not (tmp_path / "llm_world_prompt_pack" / "events.json").exists()


def test_visual_proposal_artifact_validates_world_targets(world):
    artifact = VisualProposalArtifact(
        artifact_id="visual_room_foyer",
        request=VisualGenerationRequest(
            request_id="visual_request_foyer",
            world_id=world.world_id,
            seed=123,
            style="painted gothic point-and-click background",
            tone=["gothic", "inspectable"],
        ),
        targets=[
            VisualTargetProposal(
                target_id="room_foyer",
                target_kind="room",
                prompt="A readable gothic foyer background with inspectable exits.",
                negative_prompt="blurred text, hidden doors",
                hotspots=[
                    VisualHotspotReference(
                        hotspot_id="hotspot_elias",
                        target_id="npc_elias_crow",
                        target_kind="npc",
                        label="Elias Crow",
                    )
                ],
            )
        ],
    )

    report = validate_visual_proposal_artifact(world, artifact)

    assert report.is_valid, report.errors


def test_visual_proposal_artifact_rejects_missing_hotspot_target(world):
    artifact = VisualProposalArtifact(
        artifact_id="visual_bad_hotspot",
        request=VisualGenerationRequest(
            request_id="visual_request_bad_hotspot",
            world_id=world.world_id,
            seed=123,
            style="painted gothic point-and-click background",
        ),
        targets=[
            VisualTargetProposal(
                target_id="room_foyer",
                target_kind="room",
                prompt="A readable gothic foyer background.",
                hotspots=[
                    VisualHotspotReference(
                        hotspot_id="hotspot_missing",
                        target_id="item_missing_key",
                        target_kind="item",
                        label="Missing key",
                    )
                ],
            )
        ],
    )

    report = validate_visual_proposal_artifact(world, artifact)

    assert not report.is_valid
    assert any("item_missing_key" in error for error in report.errors)


def test_generation_artifact_store_writes_visual_artifact_without_save(tmp_path, world):
    store = GenerationArtifactStore(tmp_path)
    artifact = VisualProposalArtifact(
        artifact_id="visual_room_foyer",
        request=VisualGenerationRequest(
            request_id="visual_request_foyer",
            world_id=world.world_id,
            seed=123,
            style="painted gothic point-and-click background",
        ),
        targets=[
            VisualTargetProposal(
                target_id="room_foyer",
                target_kind="room",
                prompt="A readable gothic foyer background.",
            )
        ],
    )

    artifact_path = store.write_visual_proposal_artifact("visual_room_foyer", artifact)

    data = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert data["artifact_id"] == "visual_room_foyer"
    assert data["targets"][0]["target_id"] == "room_foyer"
    assert not (tmp_path / "visual_room_foyer" / "save.json").exists()
    assert not (tmp_path / "visual_room_foyer" / "events.json").exists()
