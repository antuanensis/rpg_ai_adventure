# ADR 0005: SQLite Provenance Store For LLM Artifacts

## Status

Accepted

## Date

2026-06-18

## Context

JSON files remain the right persistence format for the current CLI world and
save MVP because they are readable, diffable, and easy to replay. The LLM
proposal layers now include offline world attempts, prompt context plans,
narrative records, dialogue records, patch proposals, repair prompts, and visual
proposal artifacts. Runtime generation should not become serious until prompts,
raw model outputs, proposal decisions, accepted narrative records, and links to
committed events can be queried consistently.

## Decision

Add an optional standard-library SQLite provenance store beside the existing
JSON artifact store.

The SQLite store records:

- prompt context plans
- model outputs
- proposal status decisions
- accepted narrative records
- links from accepted records or proposals to existing committed events

The store does not replace JSON world files or JSON save files, and it does not
append gameplay events. Event links are references to events committed through
deterministic runtime rules elsewhere.

## Alternatives Considered

- Keep only JSON artifacts. Rejected for provenance because querying across many
  prompts, outputs, decisions, and event links would become brittle.
- Replace world and save persistence with SQLite immediately. Rejected because
  the deterministic CLI MVP still benefits from simple readable JSON and does
  not need a migration yet.
- Add a vector or graph database now. Rejected because current provenance needs
  relational indexing, not semantic retrieval or graph-scale traversal.

## Consequences

Benefits:

- supports indexed provenance queries before runtime generation
- keeps prompt/output/proposal/event-link records out of gameplay saves
- uses only Python's standard library
- preserves JSON as the authored-world and save-file format

Costs:

- adds a second persistence surface to test and document
- future runtime generation still needs explicit integration points and
  migration rules

## Follow-Up Tasks

- Integrate SQLite provenance writes into future runtime narrative/dialogue
  flows once those flows exist.
- Add query/reporting tools when enough provenance records exist to justify
  them.
