# Persistence

## Current Format

The current MVP uses JSON files:

- world files store authored or accepted `WorldContract` data
- save files store `GameSession` plus ordered `Event` records
- generated proposal artifacts store prompt, raw output, parsed data,
  validation outcome, and accepted or rejected status
- layered LLM proposal artifacts can store prompt context plans, runtime patch
  proposals, narrative responses, and dialogue turn proposals

## Why JSON Now

JSON is readable, diffable, simple to test, and appropriate for a local CLI
prototype. It also supports the event-sourcing goal: state can be rebuilt from
initial session data plus the event log.

## Migration Triggers

Consider SQLite or another persistence layer when the project needs:

- indexed querying across many generated worlds
- larger save files
- concurrent writes
- richer validation queries
- packaged adventure libraries
- runtime prompt/output provenance
- accepted and rejected narrative or dialogue records
- links between model outputs, proposal decisions, and committed events

Any migration should have a spec, an ADR, tests, and example conversion notes.

Vector or graph databases should wait until retrieval and consistency queries
outgrow SQLite-backed provenance and simple Python graph traversal.
