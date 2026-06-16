from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from backend.core.validators import ValidationReport, validate_world
from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.prompts import build_world_prompt
from backend.generation.proposals import WorldModelAdapter
from backend.models.generation import (
    GenerationAttempt,
    GenerationRequest,
    RawModelOutput,
    ValidationOutcome,
    WorldProposal,
)
from backend.models.schemas import WorldContract


class WorldGenerationPipeline:
    """Accepts or rejects complete world proposals from a model adapter."""

    def __init__(self, adapter: WorldModelAdapter, artifact_store: GenerationArtifactStore | None = None) -> None:
        self.adapter = adapter
        self.artifact_store = artifact_store or GenerationArtifactStore()

    def run(self, request: GenerationRequest) -> GenerationAttempt:
        request = self._with_prompt(request)
        raw_output = self.adapter.generate_world(request)
        attempt_id = f"attempt_{request.request_id}"
        artifact_dir = self.artifact_store.write_inputs(attempt_id, request, raw_output)

        proposal = self._parse_world(raw_output.text)
        if proposal.raw_json is not None:
            self.artifact_store.write_parsed_json(attempt_id, proposal.raw_json)

        accepted_world_path: Path | None = None
        if proposal.world is None:
            validation = ValidationOutcome(is_valid=False, errors=proposal.parse_errors)
            status = "rejected"
            rejected_reason = "proposal could not be parsed into WorldContract"
        else:
            report = validate_world(proposal.world)
            validation = _validation_outcome_from_report(report)
            if validation.is_valid:
                accepted_world_path = self.artifact_store.write_accepted_world(attempt_id, proposal.world)
                status = "accepted"
                rejected_reason = None
            else:
                status = "rejected"
                rejected_reason = "proposal failed deterministic world validation"

        self.artifact_store.write_validation(attempt_id, validation)
        attempt = GenerationAttempt(
            attempt_id=attempt_id,
            request=request,
            raw_output=raw_output,
            proposal=proposal,
            validation=validation,
            status=status,
            artifact_dir=str(artifact_dir),
            accepted_world_path=str(accepted_world_path) if accepted_world_path else None,
            rejected_reason=rejected_reason,
        )
        self.artifact_store.write_attempt(attempt)
        return attempt

    def _with_prompt(self, request: GenerationRequest) -> GenerationRequest:
        if request.prompt:
            return request
        return request.model_copy(update={"prompt": build_world_prompt(request)})

    def _parse_world(self, text: str) -> WorldProposal:
        try:
            raw_json = json.loads(text)
        except json.JSONDecodeError as exc:
            return WorldProposal(parse_errors=[f"invalid JSON: {exc.msg} at line {exc.lineno} column {exc.colno}"])
        if not isinstance(raw_json, dict):
            return WorldProposal(raw_json={"value": raw_json}, parse_errors=["world proposal JSON must be an object"])
        try:
            world = WorldContract.model_validate(raw_json)
        except ValidationError as exc:
            return WorldProposal(raw_json=raw_json, parse_errors=_format_validation_errors(exc))
        return WorldProposal(raw_json=raw_json, world=world)


def _format_validation_errors(exc: ValidationError) -> list[str]:
    errors: list[str] = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"])
        errors.append(f"{location}: {error['msg']}" if location else error["msg"])
    return errors


def _validation_outcome_from_report(report: ValidationReport) -> ValidationOutcome:
    return ValidationOutcome(
        is_valid=report.is_valid,
        errors=report.errors,
        warnings=report.warnings,
        reachable_rooms=sorted(report.reachable_rooms),
        reachable_event_specs=sorted(report.reachable_event_specs),
    )
