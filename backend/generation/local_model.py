from __future__ import annotations

import subprocess

from backend.models.generation import GenerationRequest, RawModelOutput


class LocalModelAdapter:
    """Minimal subprocess adapter for future local small-model experiments."""

    def __init__(
        self,
        command: list[str],
        model_name: str = "local_model",
        parameters: dict | None = None,
        timeout_seconds: int = 120,
    ) -> None:
        self.command = command
        self.model_name = model_name
        self.parameters = parameters or {}
        self.timeout_seconds = timeout_seconds

    def generate_world(self, request: GenerationRequest) -> RawModelOutput:
        completed = subprocess.run(
            self.command,
            input=request.prompt,
            capture_output=True,
            check=True,
            text=True,
            timeout=self.timeout_seconds,
        )
        return RawModelOutput(
            model_name=self.model_name,
            prompt=request.prompt,
            text=completed.stdout,
            parameters=self.parameters,
            seed=request.seed,
        )
