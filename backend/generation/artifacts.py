from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.models.generation import (
    DialogueTurnProposal,
    GenerationAttempt,
    GenerationRequest,
    NarrativeResponse,
    PromptContextPlan,
    RawModelOutput,
    ValidationOutcome,
    VisualProposalArtifact,
    WorldGenerationPromptPack,
    WorldPatchProposal,
)
from backend.models.schemas import StrictModel, WorldContract


class GenerationArtifactStore:
    """Writes generation provenance without making rejected worlds playable."""

    def __init__(self, root: str | Path = "generated") -> None:
        self.root = Path(root)

    def attempt_dir(self, attempt_id: str) -> Path:
        return self.root / attempt_id

    def write_inputs(
        self,
        attempt_id: str,
        request: GenerationRequest,
        raw_output: RawModelOutput,
    ) -> Path:
        directory = self.attempt_dir(attempt_id)
        directory.mkdir(parents=True, exist_ok=True)
        self._write_json(directory / "request.json", request.model_dump(mode="json"))
        self._write_json(directory / "raw_model_output.json", raw_output.model_dump(mode="json"))
        (directory / "prompt.txt").write_text(raw_output.prompt, encoding="utf-8")
        (directory / "raw_output.txt").write_text(raw_output.text, encoding="utf-8")
        return directory

    def write_parsed_json(self, attempt_id: str, raw_json: dict[str, Any]) -> None:
        self._write_json(self.attempt_dir(attempt_id) / "parsed_world_input.json", raw_json)

    def write_validation(self, attempt_id: str, validation: ValidationOutcome) -> None:
        self._write_json(self.attempt_dir(attempt_id) / "validation_report.json", validation.model_dump(mode="json"))

    def write_accepted_world(self, attempt_id: str, world: WorldContract) -> Path:
        path = self.attempt_dir(attempt_id) / "accepted_world.json"
        self._write_json(path, world.model_dump(mode="json"))
        return path

    def write_attempt(self, attempt: GenerationAttempt) -> None:
        self._write_json(self.attempt_dir(attempt.attempt_id) / "attempt.json", attempt.model_dump(mode="json"))

    def write_world_patch_proposal(self, artifact_id: str, proposal: WorldPatchProposal) -> Path:
        return self._write_model_artifact(artifact_id, "world_patch_proposal.json", proposal)

    def write_prompt_context_plan(self, artifact_id: str, plan: PromptContextPlan) -> Path:
        return self._write_model_artifact(artifact_id, "prompt_context_plan.json", plan)

    def write_narrative_response(self, artifact_id: str, response: NarrativeResponse) -> Path:
        return self._write_model_artifact(artifact_id, "narrative_response.json", response)

    def write_dialogue_turn_proposal(self, artifact_id: str, proposal: DialogueTurnProposal) -> Path:
        return self._write_model_artifact(artifact_id, "dialogue_turn_proposal.json", proposal)

    def write_world_generation_prompt_pack(self, artifact_id: str, prompt_pack: WorldGenerationPromptPack) -> Path:
        return self._write_model_artifact(artifact_id, "world_generation_prompt_pack.json", prompt_pack)

    def write_visual_proposal_artifact(self, artifact_id: str, artifact: VisualProposalArtifact) -> Path:
        return self._write_model_artifact(artifact_id, "visual_proposal_artifact.json", artifact)

    def _write_model_artifact(self, artifact_id: str, filename: str, model: StrictModel) -> Path:
        path = self.attempt_dir(artifact_id) / filename
        self._write_json(path, model.model_dump(mode="json"))
        return path

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
