# Persistence

## Current Format

The current MVP uses JSON files for authoritative authored and gameplay data:

- world files store authored or accepted `WorldContract` data
- save files store `GameSession` plus ordered `Event` records
- generated proposal artifacts store prompt, raw output, parsed data,
  validation outcome, and accepted or rejected status
- layered LLM proposal artifacts can store prompt context plans, runtime patch
  proposals, narrative responses, and dialogue turn proposals

The project also has an optional SQLite provenance store for LLM-facing records:

- prompt context plans
- model outputs
- proposal status decisions
- accepted narrative records
- links from accepted records or proposals to existing committed events

## Why JSON Now

JSON is readable, diffable, simple to test, and appropriate for a local CLI
prototype. It also supports the event-sourcing goal: state can be rebuilt from
initial session data plus the event log.

SQLite provenance does not replace world or save JSON. It is for querying model
and proposal history before runtime generation becomes serious.

## Migration Triggers

Consider migrating more data into SQLite or another persistence layer when the
project needs:

- indexed querying across many generated worlds
- larger save files
- concurrent writes
- richer validation queries
- packaged adventure libraries
- authoritative save/event storage instead of JSON files

Any migration should have a spec, an ADR, tests, and example conversion notes.

Vector or graph databases should wait until retrieval and consistency queries
outgrow SQLite-backed provenance and simple Python graph traversal.
