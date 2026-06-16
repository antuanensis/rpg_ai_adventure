from __future__ import annotations

import json
from pathlib import Path

from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.pipeline import WorldGenerationPipeline
from backend.models.generation import GenerationRequest, RawModelOutput


class FakeAdapter:
    model_name = "fake_model"

    def __init__(self, text: str) -> None:
        self.text = text

    def generate_world(self, request: GenerationRequest) -> RawModelOutput:
        return RawModelOutput(
            model_name=self.model_name,
            prompt=request.prompt,
            text=self.text,
            parameters={"temperature": 0},
            seed=request.seed,
        )


def _request(request_id: str = "request_test") -> GenerationRequest:
    return GenerationRequest(
        request_id=request_id,
        seed=123,
        genre="gothic_survival_horror",
        room_count=6,
        tone=["test"],
    )


def _world_text(world) -> str:
    return json.dumps(world.model_dump(mode="json"))


def test_generation_pipeline_accepts_valid_world(tmp_path, world):
    pipeline = WorldGenerationPipeline(FakeAdapter(_world_text(world)), GenerationArtifactStore(tmp_path))

    attempt = pipeline.run(_request("request_valid"))

    assert attempt.accepted
    assert attempt.validation.is_valid
    assert attempt.accepted_world_path is not None
    accepted_path = Path(attempt.accepted_world_path)
    assert accepted_path.exists()
    accepted_data = json.loads(accepted_path.read_text(encoding="utf-8"))
    assert accepted_data["world_id"] == world.world_id
    assert "events" not in accepted_data
    assert (Path(attempt.artifact_dir) / "attempt.json").exists()
    assert (Path(attempt.artifact_dir) / "raw_output.txt").exists()


def test_generation_pipeline_rejects_invalid_json(tmp_path):
    pipeline = WorldGenerationPipeline(FakeAdapter("{not json"), GenerationArtifactStore(tmp_path))

    attempt = pipeline.run(_request("request_bad_json"))

    assert not attempt.accepted
    assert attempt.accepted_world_path is None
    assert "could not be parsed" in attempt.rejected_reason
    assert any("invalid JSON" in error for error in attempt.validation.errors)
    assert not (Path(attempt.artifact_dir) / "accepted_world.json").exists()


def test_generation_pipeline_rejects_schema_valid_invalid_world(tmp_path, world):
    data = world.model_dump(mode="json")
    data["rooms"][0]["exits"][0]["target_room_id"] = "room_nowhere"
    pipeline = WorldGenerationPipeline(FakeAdapter(json.dumps(data)), GenerationArtifactStore(tmp_path))

    attempt = pipeline.run(_request("request_invalid_world"))

    assert not attempt.accepted
    assert attempt.accepted_world_path is None
    assert attempt.rejected_reason == "proposal failed deterministic world validation"
    assert any("room_nowhere" in error for error in attempt.validation.errors)
    assert not (Path(attempt.artifact_dir) / "accepted_world.json").exists()


def test_generation_attempt_provenance_does_not_create_gameplay_save(tmp_path, world):
    pipeline = WorldGenerationPipeline(FakeAdapter(_world_text(world)), GenerationArtifactStore(tmp_path))

    attempt = pipeline.run(_request("request_no_events"))

    artifact_dir = Path(attempt.artifact_dir)
    attempt_data = json.loads((artifact_dir / "attempt.json").read_text(encoding="utf-8"))
    assert attempt.accepted
    assert "session" not in attempt_data
    assert "events" not in attempt_data
    assert not (artifact_dir / "save.json").exists()


def test_generation_pipeline_preserves_quality_warnings_on_accepted_world(tmp_path, world):
    data = world.model_dump(mode="json")
    data["tone"] = []
    data["rules"] = []
    data["forbidden_content"] = []
    pipeline = WorldGenerationPipeline(FakeAdapter(json.dumps(data)), GenerationArtifactStore(tmp_path))

    attempt = pipeline.run(_request("request_warning"))

    assert attempt.accepted
    assert attempt.validation.is_valid
    assert "world has no tone guidance" in attempt.validation.warnings
