from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.pipeline import WorldGenerationPipeline
from backend.generation.prompts import build_world_prompt_pack
from backend.generation.repair_prompts import WorldRepairPromptError, build_world_repair_prompt
from backend.models.generation import (
    WORLD_GENERATION_STAGE_ORDER,
    GenerationRequest,
    RawModelOutput,
    WorldGenerationPromptPack,
    WorldGenerationStagePrompt,
)
from backend.models.schemas import WorldContract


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


def _request() -> GenerationRequest:
    return GenerationRequest(
        request_id="request_staged_world",
        seed=123,
        genre="gothic_survival_horror",
        room_count=6,
        tone=["gothic", "inspectable"],
    )


def test_world_prompt_pack_has_ordered_fixed_format_stages():
    prompt_pack = build_world_prompt_pack(_request())

    assert [prompt.stage for prompt in prompt_pack.prompts] == list(WORLD_GENERATION_STAGE_ORDER)
    assert prompt_pack.prompts[0].expected_format["world_id"] == "world_gallery_escape"
    assert "rooms" in prompt_pack.prompts[1].expected_format
    assert "entities" in prompt_pack.prompts[2].expected_format
    assert "puzzles" in prompt_pack.prompts[3].expected_format
    assert "interaction_rules" in prompt_pack.prompts[4].expected_format
    assert "starting_room_id" in prompt_pack.prompts[5].expected_format


def test_assembly_expected_format_is_parseable_world_contract():
    prompt_pack = build_world_prompt_pack(_request())
    assembly_format = prompt_pack.prompts[-1].expected_format

    world = WorldContract.model_validate(assembly_format)

    assert world.world_id == "world_gallery_escape"
    assert all(isinstance(rule, str) for rule in world.rules)
    assert world.endings[0].description
    assert all("<" not in value and ">" not in value for value in _string_values(assembly_format))
    assert "DOOR_UNLOCKED:exit_gallery_north" in world.quests[0].required_events


def test_stage_prompts_explain_json_boundary_and_prior_context():
    prompt_pack = build_world_prompt_pack(_request())
    assembly_prompt = prompt_pack.prompts[-1].prompt

    for stage_prompt in prompt_pack.prompts:
        assert "Output only one valid JSON object" in stage_prompt.prompt
        assert "stable lowercase snake_case IDs" in stage_prompt.prompt
        assert "event logs" in stage_prompt.prompt

    assert "worldContract" in assembly_prompt
    assert "PRIOR_STAGE_JSON" in assembly_prompt
    assert "bare WorldContract object only" in assembly_prompt
    assert "Copy accepted arrays and scalar values from PRIOR_STAGE_JSON" in assembly_prompt
    assert "The top-level rules field must be a list of strings" in assembly_prompt


def test_prompt_pack_rejects_missing_or_reordered_stages():
    valid_pack = build_world_prompt_pack(_request())

    with pytest.raises(ValidationError, match="missing prompt stages"):
        WorldGenerationPromptPack(
            request_id=valid_pack.request_id,
            seed=valid_pack.seed,
            genre=valid_pack.genre,
            room_count=valid_pack.room_count,
            tone=valid_pack.tone,
            prompts=valid_pack.prompts[:-1],
        )

    reordered = [valid_pack.prompts[1], valid_pack.prompts[0], *valid_pack.prompts[2:]]
    with pytest.raises(ValidationError, match="prompt stages must be ordered"):
        WorldGenerationPromptPack(
            request_id=valid_pack.request_id,
            seed=valid_pack.seed,
            genre=valid_pack.genre,
            room_count=valid_pack.room_count,
            tone=valid_pack.tone,
            prompts=reordered,
        )


def test_stage_prompt_rejects_empty_expected_format():
    with pytest.raises(ValidationError):
        WorldGenerationStagePrompt(
            stage="world_brief",
            title="World brief",
            prompt="Create JSON.",
            expected_format={},
        )


def test_world_repair_prompt_summarizes_rejected_validation_errors(tmp_path, world):
    data = world.model_dump(mode="json")
    data["quests"][0]["required_events"].append("ITEM_ACQUIRED:item_missing_relic")
    attempt = WorldGenerationPipeline(
        FakeAdapter(WorldContract.model_validate(data).model_dump_json()),
        GenerationArtifactStore(tmp_path),
    ).run(_request())

    prompt = build_world_repair_prompt(attempt)

    assert "Output exactly one complete corrected WorldContract JSON object" in prompt
    assert "Prefer minimal structural repairs" in prompt
    assert "ITEM_ACQUIRED:item_missing_relic" in prompt
    assert '"world_id": "world_gothic_manor"' in prompt
    assert "reachable_rooms:" in prompt
    assert "event logs" in prompt
    assert "worldContract" in prompt


def test_world_repair_prompt_rejects_accepted_attempt(tmp_path, world):
    attempt = WorldGenerationPipeline(
        FakeAdapter(world.model_dump_json()),
        GenerationArtifactStore(tmp_path),
    ).run(_request())

    with pytest.raises(WorldRepairPromptError, match="already accepted"):
        build_world_repair_prompt(attempt)


def _string_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _string_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from _string_values(child)
