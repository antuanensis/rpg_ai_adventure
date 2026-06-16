# Regression Plan

## Core Regression Set

Run this set before merging meaningful backend changes:

```bash
.venv/bin/pytest
.venv/bin/python tools/validate_world.py backend/examples/gothic_manor_world.json
.venv/bin/python tools/playthrough_world.py backend/examples/gothic_manor_world.json --script backend/examples/gothic_manor_playthrough.json
```

## When Schemas Change

- Update examples.
- Update validators.
- Update generation proposal parsing.
- Update specs.
- Add tests for valid and invalid data.

## When Rules Change

- Add tests for accepted and rejected actions.
- Confirm emitted events are explicit and replayable.
- Run the gothic manor scripted playthrough.

## When Generation Changes

- Test valid fake output.
- Test invalid JSON rejection.
- Test schema-valid but world-invalid rejection.
- Test generated-attempt review output, including malformed artifacts.
- Confirm rejected attempts do not create accepted worlds.
- Confirm generation does not create gameplay sessions or events.
- Test local-command wrappers with deterministic fake commands before trying a
  real model.
- Test Ollama adapter request construction without requiring a running model.
- Test runtime patch proposals against world IDs, target IDs, allowed proposal
  events, and required event history.
- Test that narrative or dialogue state changes require structured patch
  proposals.
