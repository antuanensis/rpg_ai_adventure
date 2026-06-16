from __future__ import annotations

import json
from pathlib import Path

from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.pipeline import WorldGenerationPipeline
from backend.models.generation import GenerationRequest, RawModelOutput
from tools.review_generation_attempts import main as review_main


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


def _request(request_id: str) -> GenerationRequest:
    return GenerationRequest(
        request_id=request_id,
        seed=123,
        genre="gothic_survival_horror",
        room_count=6,
        tone=["test"],
    )


def test_review_generation_attempts_summarizes_accepted_rejected_and_malformed(tmp_path, world, capsys):
    accepted_pipeline = WorldGenerationPipeline(
        FakeAdapter(json.dumps(world.model_dump(mode="json"))),
        GenerationArtifactStore(tmp_path),
    )
    accepted_pipeline.run(_request("request_accepted"))

    rejected_pipeline = WorldGenerationPipeline(FakeAdapter("{not json"), GenerationArtifactStore(tmp_path))
    rejected_pipeline.run(_request("request_rejected"))

    malformed_dir = tmp_path / "attempt_malformed"
    malformed_dir.mkdir()
    (malformed_dir / "attempt.json").write_text("{bad", encoding="utf-8")

    exit_code = review_main([str(tmp_path)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Accepted: 1" in output
    assert "Rejected: 1" in output
    assert "Malformed: 1" in output
    assert "attempt_request_accepted: ACCEPTED" in output
    assert "accepted_world:" in output
    assert "attempt_request_rejected: REJECTED" in output
    assert "parse_errors:" in output
    assert "invalid JSON" in output
    assert "attempt_malformed: MALFORMED" in output
    assert not (tmp_path / "attempt_request_rejected" / "accepted_world.json").exists()
    assert not (tmp_path / "attempt_request_rejected" / "save.json").exists()


def test_review_generation_attempts_can_emit_json(tmp_path, world, capsys):
    pipeline = WorldGenerationPipeline(
        FakeAdapter(json.dumps(world.model_dump(mode="json"))),
        GenerationArtifactStore(tmp_path),
    )
    pipeline.run(_request("request_json_review"))

    exit_code = review_main([str(tmp_path), "--json"])

    data = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert data["counts"] == {"accepted": 1, "malformed": 0, "rejected": 0}
    assert data["attempts"][0]["attempt_id"] == "attempt_request_json_review"
