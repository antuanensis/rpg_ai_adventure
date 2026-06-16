from __future__ import annotations

from typing import Protocol

from backend.models.generation import GenerationRequest, RawModelOutput


class WorldModelAdapter(Protocol):
    """Interface for local or remote world proposal sources."""

    model_name: str

    def generate_world(self, request: GenerationRequest) -> RawModelOutput:
        """Return raw text that should contain a complete world contract.

        Implementations must not commit events or mutate game state. Returned
        text is parsed, validated, and either accepted as a world artifact or
        rejected with provenance.
        """
        raise NotImplementedError
