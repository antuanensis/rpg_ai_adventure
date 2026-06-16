from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from backend.models.generation import GenerationRequest, RawModelOutput


class OllamaAdapter:
    """Local Ollama adapter using JSON mode output.

    Pydantic and deterministic world validation remain the acceptance boundary.
    """

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434",
        options: dict[str, Any] | None = None,
        timeout_seconds: int = 120,
    ) -> None:
        self.model = model
        self.model_name = f"ollama:{model}"
        self.base_url = base_url.rstrip("/")
        self.options = {"temperature": 0, **(options or {})}
        self.timeout_seconds = timeout_seconds

    def generate_world(self, request: GenerationRequest) -> RawModelOutput:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": request.prompt}],
            "stream": False,
            "format": "json",
            "options": self.options,
        }
        api_request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(api_request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            detail = f": {body}" if body else ""
            raise RuntimeError(f"Ollama request failed with HTTP {exc.code}{detail}") from exc
        content = data.get("message", {}).get("content")
        if not isinstance(content, str):
            raise ValueError("Ollama response did not include message.content")
        return RawModelOutput(
            model_name=self.model_name,
            prompt=request.prompt,
            text=content,
            parameters={
                "provider": "ollama",
                "base_url": self.base_url,
                "options": self.options,
                "format": "json",
                "validated_schema": "WorldContract",
            },
            seed=request.seed,
        )
