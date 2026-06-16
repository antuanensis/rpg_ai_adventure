# Test Strategy

## Test Philosophy

Tests should prove deterministic behavior, validation boundaries, and proposal
safety. Generated content tests should check invariants and validation outcomes,
not exact prose.

## Required Test Types

- Pydantic schema validation
- world-contract validation
- deterministic rule-engine behavior
- event sourcing and replay
- JSON persistence
- invalid action rejection
- full example playthrough
- generation proposal acceptance and rejection
- artifact provenance
- command-line tool smoke tests

## Commands

```bash
.venv/bin/pytest
.venv/bin/python tools/validate_world.py backend/examples/gothic_manor_world.json
.venv/bin/python tools/playthrough_world.py backend/examples/gothic_manor_world.json --script backend/examples/gothic_manor_playthrough.json
```

For manual CLI play:

```bash
.venv/bin/python -m backend.cli.play_cli backend/examples/gothic_manor_world.json
```

## What Must Be Tested Before Completion

- The gothic manor example still validates.
- The scripted gothic manor playthrough still reaches the ending.
- New deterministic rules append expected events and reject invalid actions.
- New generation tools do not create gameplay saves or append gameplay events.
- Schema changes are reflected in examples, validators, and tests.

## Regression Risks

- event replay diverges from direct action resolution
- invalid generated worlds become accepted
- locked rooms become reachable without required events
- item or puzzle dependencies become impossible
- CLI affordances drift from available deterministic actions
- docs and task files describe stale commands

## Manual QA Checklist

- Run the validation command on the example world.
- Run the scripted playthrough command.
- Start the CLI and confirm the first room, inventory, and quit paths work.
- Inspect generated artifacts manually when generation code changes.
- Confirm docs mention any new commands or behavior.
