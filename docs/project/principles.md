# Project Principles

## State Authority

The deterministic engine owns permanent state. AI output is proposal data until
schemas, validators, rule checks, and event commits accept it.

## Playability First

Prefer one complete, testable, playable slice over several exciting incomplete
systems.

## Inspectability

Worlds, saves, event logs, validation reports, prompts, raw outputs, and
proposal decisions should be readable by humans.

## Bounded Generation

Generation should operate inside explicit constraints: stable IDs, schemas,
declared dependencies, puzzle solutions, reachable rooms, and known endings.

## Layered LLM Output

LLMs can create initial worlds, runtime patch proposals, narration, dialogue,
prompt plans, and visual proposals. Each layer has a typed contract and remains
proposal data until validation accepts it.

Prose alone never mutates state. If narrative or dialogue implies a state
change, it must include a structured proposal that can be reviewed, rejected, or
committed by deterministic code.

## Best Available Tooling

Do not choose a weaker architecture only because a library or local service is
not installed yet. Research the best current solution, document dependency
tradeoffs, and let the user approve and install required tools.

This does not permit casual dependencies: every meaningful dependency still
needs a spec or ADR justification.

## Durable Memory

Important project state belongs in docs, tasks, ADRs, specs, tests, and examples,
not only in chat history.
