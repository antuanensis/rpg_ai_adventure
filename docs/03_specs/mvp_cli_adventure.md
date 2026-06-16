# MVP CLI Adventure Backend

## Status

Implemented initial deterministic skeleton on 2026-06-05.

## Purpose

Build the first playable backend for Labyrinth Engine without graphics, AI calls,
Godot, ComfyUI, SAM, or generated runtime content. The prototype proves that a
small adventure can be loaded, validated, played, saved, and replayed from an
event log.

## Scope

The MVP includes:

- strict Pydantic world, session, action, player state, and event schemas
- JSON-file world and save persistence
- event-sourced state rebuilding
- deterministic rules for movement, inspection, containers, inventory, item use,
  NPC dialogue, puzzle solving, and ending completion
- a static `gothic_manor_world.json` example world
- validators for references, reachability, locks, quest dependencies, puzzle
  requirements, and ending achievability
- a text CLI for local play
- developer tools for world validation and scripted playthrough checks
- `ActionResult.available_actions` for CLI and future client affordances
- pytest coverage for core behavior

## Explicit Non-Scope

This implementation does not include:

- LLM calls
- generated worlds
- image generation
- ComfyUI
- Godot client logic
- combat
- freeform action interpretation
- RAG, vector stores, or graph databases

Future AI modules must produce proposals only. Proposals must be parsed,
validated, and converted into deterministic rules or events before permanent
state can change.

## Core Modules

- `backend/models/schemas.py`: strict Pydantic contracts
- `backend/core/event_log.py`: append-only event creation
- `backend/core/state_engine.py`: rebuilds current state from events
- `backend/core/rule_engine.py`: resolves player actions into events
- `backend/core/validators.py`: validates authored world contracts
- `backend/storage/json_store.py`: JSON world and save-file persistence
- `backend/cli/play_cli.py`: deterministic text CLI
- `backend/examples/gothic_manor_world.json`: static test adventure
- `tools/validate_world.py`: validation report command
- `tools/playthrough_world.py`: scripted playthrough command

## Example World Requirements

`gothic_manor_world.json` contains:

- 6 rooms
- at least 8 interactable items/entities
- 2 NPCs
- 1 main quest
- 2 puzzles
- 1 ending

The validator must prove that the crypt and ending are reachable by deterministic
play before the world can be used.

## Definition of Done

- `validate_world` accepts the example world
- locked routes cannot be traversed before unlock events
- inventory changes are represented by `ITEM_ACQUIRED`
- puzzle completion is represented by `PUZZLE_SOLVED`
- ending completion is represented by `ENDING_TRIGGERED`
- invalid actions do not append events
- action results include available next actions
- JSON save/load preserves the session and event log
- validation and playthrough tools pass for the example world
- pytest passes
