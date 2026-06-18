from __future__ import annotations

import json

from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.pipeline import WorldGenerationPipeline
from backend.models.generation import GenerationRequest, NarrativeResponse, PromptContextPlan, RawModelOutput
from backend.models.schemas import Event
from backend.storage.provenance import SQLiteProvenanceStore


class FakeAdapter:
    model_name = "fake_model"

    def __init__(self, text: str) -> None:
        self.text = text

    def generate_world(self, request):
        return RawModelOutput(
            model_name=self.model_name,
            prompt=request.prompt,
            text=self.text,
            parameters={"temperature": 0},
            seed=request.seed,
        )


def test_sqlite_provenance_records_prompt_output_status_narrative_and_event_link(tmp_path, world):
    store = SQLiteProvenanceStore(tmp_path / "provenance.sqlite")
    prompt_plan = PromptContextPlan(
        plan_id="plan_elias_line",
        world_id=world.world_id,
        layer="dialogue",
        purpose="Elias dialogue response",
        prompt="Use known facts about Elias.",
        context_target_ids=["npc_elias_crow"],
        source_event_ids=["event_000001"],
        instructions=["Keep state changes structured."],
    )
    raw_output = RawModelOutput(
        model_name="fake_dialogue_model",
        prompt=prompt_plan.prompt,
        text='{"response_id":"narrative_elias_line"}',
        parameters={"temperature": 0},
        seed=123,
    )
    narrative = NarrativeResponse(
        response_id="narrative_elias_line",
        world_id=world.world_id,
        purpose="system_narration",
        text="Elias watches the bell rope sway.",
        referenced_ids=["npc_elias_crow"],
        prompt_plan_id=prompt_plan.plan_id,
        metadata={"reviewed": True},
    )
    event = Event(
        event_id="event_000001",
        game_id="game_test",
        actor_id="player",
        event_type="PUZZLE_SOLVED",
        target_id="puzzle_chapel_bell",
    )

    store.record_prompt_context_plan(prompt_plan)
    store.record_model_output("output_elias_line", "dialogue", raw_output, request_id="request_dialogue_elias")
    store.record_proposal_status(
        proposal_id="proposal_elias_line",
        layer="narrative",
        world_id=world.world_id,
        status="accepted",
        artifact_path="generated/proposal_elias_line",
        warnings=["reviewed manually"],
    )
    store.record_accepted_narrative(narrative)
    store.link_record_to_event(source_kind="narrative", source_id=narrative.response_id, event=event, world_id=world.world_id)

    assert store.count("prompt_context_plans") == 1
    assert store.count("model_outputs") == 1
    assert store.count("proposal_statuses") == 1
    assert store.count("accepted_narrative_records") == 1
    assert store.count("event_links") == 1
    prompt_row = store.fetch_one("prompt_context_plans", "plan_id", prompt_plan.plan_id)
    proposal_row = store.fetch_one("proposal_statuses", "proposal_id", "proposal_elias_line")
    narrative_row = store.fetch_one("accepted_narrative_records", "response_id", narrative.response_id)
    assert prompt_row is not None
    assert json.loads(prompt_row["context_target_ids_json"]) == ["npc_elias_crow"]
    assert proposal_row is not None
    assert proposal_row["status"] == "accepted"
    assert json.loads(proposal_row["warnings_json"]) == ["reviewed manually"]
    assert narrative_row is not None
    assert narrative_row["text"] == "Elias watches the bell rope sway."
    assert not (tmp_path / "save.json").exists()
    assert not (tmp_path / "events.json").exists()


def test_sqlite_provenance_records_generation_attempt_status(tmp_path, world):
    pipeline = WorldGenerationPipeline(
        FakeAdapter(json.dumps(world.model_dump(mode="json"))),
        GenerationArtifactStore(tmp_path / "generated"),
    )
    attempt = pipeline.run(
        request=GenerationRequest(
            request_id="request_sqlite_world",
            seed=123,
            tone=["gothic"],
        )
    )
    store = SQLiteProvenanceStore(tmp_path / "provenance.sqlite")

    store.record_generation_attempt(attempt)

    output_row = store.fetch_one("model_outputs", "output_id", "attempt_request_sqlite_world_raw_output")
    proposal_row = store.fetch_one("proposal_statuses", "proposal_id", "attempt_request_sqlite_world")
    assert output_row is not None
    assert output_row["request_id"] == "request_sqlite_world"
    assert proposal_row is not None
    assert proposal_row["status"] == "accepted"
    assert proposal_row["world_id"] == world.world_id
