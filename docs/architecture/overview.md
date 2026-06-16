# Architecture Overview

## Current Architecture

Labyrinth Engine is currently a local Python backend plus CLI. It loads
validated JSON world contracts, resolves deterministic actions, records events,
and rebuilds state from the event log.

## Planned Architecture

The backend remains the state authority. Future clients, model adapters, image
pipelines, and retrieval systems should call into deterministic contracts rather
than owning gameplay truth.

## Main Modules

- `backend/models/schemas.py` - Pydantic contracts for worlds, sessions,
  actions, results, player state, and events
- `backend/core/validators.py` - world validation and reachability checks
- `backend/core/rule_engine.py` - deterministic action resolution
- `backend/core/state_engine.py` - event-sourced state reconstruction
- `backend/core/event_log.py` - event creation and append-only log helpers
- `backend/storage/json_store.py` - JSON persistence
- `backend/generation/` - offline proposal pipeline, layered LLM contracts,
  provenance, proposal validators, and adapters
- `backend/cli/play_cli.py` - local text play surface
- `tools/` - developer commands for validation, playthrough, and generation

## Data Flow

1. Load a `WorldContract`.
2. Validate references, reachability, locks, puzzles, quests, and endings.
3. Create or load a `GameSession`.
4. Resolve a player action with the rule engine.
5. Commit accepted mechanical outcomes as events.
6. Rebuild visible state from the starting session plus ordered events.
7. Save the session and event log as JSON.

Offline generation uses a separate flow:

1. Build a prompt from deterministic constraints.
2. Capture raw model output.
3. Parse into `WorldContract`.
4. Validate the world.
5. Save accepted worlds or rejected attempts with provenance.

Future runtime LLM output uses layered proposals:

1. Build a `PromptContextPlan` from current world, event history, and known
   context.
2. Capture model output as narrative, dialogue, or patch proposal data.
3. Validate referenced IDs, event-history requirements, and allowed proposal
   event types.
4. Store accepted or rejected proposal artifacts.
5. Commit only deterministic events after a separate acceptance step.

## External Dependencies

Current required runtime dependency:

- Pydantic

Current test dependency:

- pytest

Future integrations should be optional until a task and ADR justify them.
Missing local installations are not blockers during design: research the best
tool, document the tradeoff, and let the user install approved dependencies.

## Persistence

The CLI MVP uses readable JSON files for worlds and saves. See
`docs/04_adr/0001-json-file-persistence-for-cli-mvp.md`.

## Testing Approach

Pytest verifies schemas, validation, event sourcing, rule behavior, persistence,
playthroughs, and generation proposal boundaries. The gothic manor world is the
main deterministic regression fixture.

## Open Architecture Questions

- When should JSON persistence give way to SQLite?
- What API boundary should a future Godot client use?
- What SQLite schema should store runtime prompts, responses, proposal status,
  and event links?
- What provenance format is sufficient for model experiments over time?
