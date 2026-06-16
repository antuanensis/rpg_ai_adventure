# ADR 0002: Offline World Generation Proposals Before Runtime AI

## Status

Accepted on 2026-06-05.

## Context

The deterministic CLI MVP can validate and play one authored static world.
The project now needs a path toward AI-generated worlds, but runtime freeform
LLM interaction would risk bypassing the event-sourced rule engine before the
validation and provenance tools are mature.

## Decision

Add an offline generation proposal pipeline first.

Models may propose complete `WorldContract` JSON. The backend then:

- stores prompt and raw output provenance
- parses the output with Pydantic
- validates references, reachability, locks, quest dependencies, puzzles, and
  endings
- writes an accepted world artifact only if validation passes
- records rejected attempts without making them playable

No generation path may create `GameSession` saves or append gameplay `Event`
records.

## Consequences

Benefits:

- local small models can be tested safely
- bad model output becomes inspectable data, not broken gameplay
- the deterministic validator remains the authority
- future OpenAI or other model providers can plug into the same adapter

Costs:

- generation is not interactive yet
- initial local model results may require prompt iteration
- validator coverage becomes the limiting factor for generation quality

Runtime freeform player-action interpretation is deferred until generated static
worlds and proposal rejection are reliable.
