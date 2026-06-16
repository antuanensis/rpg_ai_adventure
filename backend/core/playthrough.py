from __future__ import annotations

from backend.core.rule_engine import RuleEngine
from backend.models.schemas import ActionRequest, ActionResult, StrictModel


class PlaythroughResult(StrictModel):
    success: bool
    steps_run: int
    final_status: str
    failure_step: int | None = None
    failure_message: str | None = None
    results: list[ActionResult]


def run_playthrough(engine: RuleEngine, script: list[ActionRequest]) -> PlaythroughResult:
    results: list[ActionResult] = []
    for index, request in enumerate(script, start=1):
        result = engine.handle(request)
        results.append(result)
        if not result.success:
            return PlaythroughResult(
                success=False,
                steps_run=index,
                final_status=result.player_state.status,
                failure_step=index,
                failure_message=result.message,
                results=results,
            )
    return PlaythroughResult(
        success=True,
        steps_run=len(script),
        final_status=engine.state.status,
        results=results,
    )
