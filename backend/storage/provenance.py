from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Literal

from backend.models.generation import (
    GenerationAttempt,
    NarrativeResponse,
    PromptContextPlan,
    RawModelOutput,
)
from backend.models.schemas import Event


ProposalStatus = Literal["accepted", "rejected"]


class SQLiteProvenanceStore:
    """SQLite provenance store for model prompts, outputs, decisions, and event links."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def record_prompt_context_plan(self, plan: PromptContextPlan) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO prompt_context_plans (
                    plan_id, world_id, layer, purpose, prompt, context_target_ids_json,
                    source_event_ids_json, instructions_json, model_preferences_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    plan.plan_id,
                    plan.world_id,
                    plan.layer,
                    plan.purpose,
                    plan.prompt,
                    _json(plan.context_target_ids),
                    _json(plan.source_event_ids),
                    _json(plan.instructions),
                    _json(plan.model_preferences),
                    plan.created_at.isoformat(),
                ),
            )

    def record_model_output(
        self,
        output_id: str,
        layer: str,
        raw_output: RawModelOutput,
        *,
        request_id: str | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO model_outputs (
                    output_id, request_id, layer, model_name, prompt, text,
                    parameters_json, seed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    output_id,
                    request_id,
                    layer,
                    raw_output.model_name,
                    raw_output.prompt,
                    raw_output.text,
                    _json(raw_output.parameters),
                    raw_output.seed,
                    raw_output.created_at.isoformat(),
                ),
            )

    def record_generation_attempt(self, attempt: GenerationAttempt) -> None:
        self.record_model_output(
            f"{attempt.attempt_id}_raw_output",
            "initial_world",
            attempt.raw_output,
            request_id=attempt.request.request_id,
        )
        world_id = attempt.proposal.world.world_id if attempt.proposal.world else None
        if world_id is None and attempt.proposal.raw_json:
            raw_world_id = attempt.proposal.raw_json.get("world_id")
            world_id = raw_world_id if isinstance(raw_world_id, str) else None
        self.record_proposal_status(
            proposal_id=attempt.attempt_id,
            layer="initial_world",
            status=attempt.status,
            world_id=world_id,
            artifact_path=attempt.artifact_dir,
            errors=attempt.validation.errors or attempt.proposal.parse_errors,
            warnings=attempt.validation.warnings,
        )

    def record_proposal_status(
        self,
        *,
        proposal_id: str,
        layer: str,
        status: ProposalStatus,
        world_id: str | None = None,
        artifact_path: str | None = None,
        errors: list[str] | None = None,
        warnings: list[str] | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO proposal_statuses (
                    proposal_id, layer, world_id, status, artifact_path,
                    errors_json, warnings_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (
                    proposal_id,
                    layer,
                    world_id,
                    status,
                    artifact_path,
                    _json(errors or []),
                    _json(warnings or []),
                ),
            )

    def record_accepted_narrative(self, response: NarrativeResponse) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO accepted_narrative_records (
                    response_id, world_id, purpose, text, referenced_ids_json,
                    prompt_plan_id, state_change_summary, metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    response.response_id,
                    response.world_id,
                    response.purpose,
                    response.text,
                    _json(response.referenced_ids),
                    response.prompt_plan_id,
                    response.state_change_summary,
                    _json(response.metadata),
                    response.created_at.isoformat(),
                ),
            )

    def link_record_to_event(
        self,
        *,
        source_kind: str,
        source_id: str,
        event: Event,
        world_id: str | None = None,
    ) -> None:
        link_id = f"{source_kind}_{source_id}_{event.event_id}"
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO event_links (
                    link_id, source_kind, source_id, event_id, game_id, world_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (link_id, source_kind, source_id, event.event_id, event.game_id, world_id),
            )

    def count(self, table: str) -> int:
        if table not in _TABLES:
            raise ValueError(f"unknown provenance table: {table}")
        with self._connect() as connection:
            row = connection.execute(f"SELECT COUNT(*) AS count FROM {table}").fetchone()
        return int(row["count"])

    def fetch_one(self, table: str, key_column: str, key_value: str) -> dict[str, Any] | None:
        if table not in _TABLES:
            raise ValueError(f"unknown provenance table: {table}")
        if key_column not in _KEY_COLUMNS:
            raise ValueError(f"unsupported key column: {key_column}")
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT * FROM {table} WHERE {key_column} = ?",
                (key_value,),
            ).fetchone()
        return dict(row) if row else None

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                PRAGMA foreign_keys = ON;

                CREATE TABLE IF NOT EXISTS prompt_context_plans (
                    plan_id TEXT PRIMARY KEY,
                    world_id TEXT NOT NULL,
                    layer TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    context_target_ids_json TEXT NOT NULL,
                    source_event_ids_json TEXT NOT NULL,
                    instructions_json TEXT NOT NULL,
                    model_preferences_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS model_outputs (
                    output_id TEXT PRIMARY KEY,
                    request_id TEXT,
                    layer TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    text TEXT NOT NULL,
                    parameters_json TEXT NOT NULL,
                    seed INTEGER,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS proposal_statuses (
                    proposal_id TEXT NOT NULL,
                    layer TEXT NOT NULL,
                    world_id TEXT,
                    status TEXT NOT NULL CHECK (status IN ('accepted', 'rejected')),
                    artifact_path TEXT,
                    errors_json TEXT NOT NULL,
                    warnings_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (proposal_id, layer)
                );

                CREATE TABLE IF NOT EXISTS accepted_narrative_records (
                    response_id TEXT PRIMARY KEY,
                    world_id TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    text TEXT NOT NULL,
                    referenced_ids_json TEXT NOT NULL,
                    prompt_plan_id TEXT,
                    state_change_summary TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS event_links (
                    link_id TEXT PRIMARY KEY,
                    source_kind TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    game_id TEXT NOT NULL,
                    world_id TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection


_TABLES = {
    "prompt_context_plans",
    "model_outputs",
    "proposal_statuses",
    "accepted_narrative_records",
    "event_links",
}
_KEY_COLUMNS = {
    "plan_id",
    "output_id",
    "proposal_id",
    "response_id",
    "link_id",
}


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True)
