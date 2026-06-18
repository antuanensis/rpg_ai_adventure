from __future__ import annotations

import json

from backend.models.generation import GenerationAttempt


class WorldRepairPromptError(ValueError):
    """Raised when an attempt cannot be used to build a repair prompt."""


REPAIR_CHECKLIST = (
    "Keep stable IDs unless a validator error proves an ID is wrong.",
    "Every visible non-hidden room must be reachable from starting_room_id.",
    "Every required EVENT_TYPE:target_id dependency must be produced by a reachable puzzle or interaction rule.",
    "Locked exits must have a reachable puzzle or interaction rule that emits DOOR_UNLOCKED for that exit_id.",
    "Ending rooms and ending required_events must be reachable through deterministic rules.",
    "Do not include gameplay sessions, save data, event logs, API keys, image data, markdown, or commentary.",
)


def build_world_repair_prompt(attempt: GenerationAttempt) -> str:
    """Build a compact JSON-only prompt for repairing a rejected world proposal."""

    if attempt.accepted:
        raise WorldRepairPromptError(f"{attempt.attempt_id} is already accepted; no repair prompt is needed")
    if attempt.proposal.raw_json is None:
        raise WorldRepairPromptError(f"{attempt.attempt_id} has no parsed JSON proposal to repair")

    errors = attempt.validation.errors or attempt.proposal.parse_errors
    if not errors:
        raise WorldRepairPromptError(f"{attempt.attempt_id} has no errors to repair")

    checklist = "\n".join(f"- {item}" for item in REPAIR_CHECKLIST)
    errors_text = "\n".join(f"- {error}" for error in errors)
    warnings_text = "\n".join(f"- {warning}" for warning in attempt.validation.warnings) or "- None."
    reachable_rooms = ", ".join(attempt.validation.reachable_rooms) or "none"
    reachable_specs = ", ".join(attempt.validation.reachable_event_specs) or "none"
    proposal_json = json.dumps(attempt.proposal.raw_json, indent=2, sort_keys=True)

    return f"""Repair this rejected Labyrinth Engine WorldContract proposal.

Output rules:
- Output exactly one complete corrected WorldContract JSON object.
- Output the bare object only; do not wrap it in worldContract or any other key.
- Preserve the original genre, tone, title, and design intent where possible.
- Prefer minimal structural repairs over rewriting the whole world.
- All permanent gameplay state changes must be represented as deterministic rules, puzzles, and events.

Repair checklist:
{checklist}

Request context:
- request_id: {attempt.request.request_id}
- seed: {attempt.request.seed}
- genre: {attempt.request.genre}
- room_count: {attempt.request.room_count}
- tone: {", ".join(attempt.request.tone) if attempt.request.tone else "none"}

Validation errors to fix:
{errors_text}

Quality warnings to improve when practical:
{warnings_text}

Reachability snapshot from the rejected proposal:
- reachable_rooms: {reachable_rooms}
- reachable_event_specs: {reachable_specs}

Rejected proposal JSON:
{proposal_json}
"""
