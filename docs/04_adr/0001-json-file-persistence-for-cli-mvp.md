# ADR 0001: JSON-File Persistence for the CLI MVP

## Status

Accepted on 2026-06-05.

## Context

The first Labyrinth Engine milestone needs a deterministic Python CLI prototype
with schemas, validators, event sourcing, a static example world, and tests.
Persistence is required, but database querying is not yet central to the
prototype.

## Decision

Use readable JSON files for the first world contract and game save format.

World JSON stores authored content. Save JSON stores:

- `GameSession`
- ordered `Event` records

The current playable state is rebuilt from the session's starting room and the
ordered event log.

## Consequences

Benefits:

- easy to inspect and diff
- simple to test
- no database setup for the CLI milestone
- fits event-sourced replay

Costs:

- no concurrent writes
- no efficient querying for larger generated worlds
- future migration will be needed if saves become large

SQLite remains an expected next persistence option once the project needs richer
querying, indexed validation data, or larger generated adventure packages.
