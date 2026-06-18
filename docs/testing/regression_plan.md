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
- Keep `backend/examples/invalid_worlds/` loading as schema-valid fixtures that
  deterministic validation must reject for known reasons.

## When Rules Change

- Add tests for accepted and rejected actions.
- Confirm emitted events are explicit and replayable.
- Run the gothic manor scripted playthrough.

## When Generation Changes

- Test valid fake output.
- Test invalid JSON rejection.
- Test schema-valid but world-invalid rejection.
- Test deterministic staged assembly when accepted stage JSON is available:
  `.venv/bin/python tools/assemble_staged_world.py --stage-dir <stage-output-dir>
  --output <raw-world.json>`.
- Test repair prompt planning for rejected parsed attempts:
  `.venv/bin/python tools/plan_world_repair.py --attempt-dir <attempt-dir>
  --output <repair-prompt.txt>`.
- Test generated-attempt review output, including malformed artifacts.
- Confirm rejected attempts do not create accepted worlds.
- Confirm generation does not create gameplay sessions or events.
- Test local-command wrappers with deterministic fake commands before trying a
  real model.
- Test Ollama adapter request construction without requiring a running model.
- Test runtime patch proposals against world IDs, target IDs, allowed proposal
  events, and required event history.
- Test `tools/review_world_patch.py` for accepted and rejected
  `WorldPatchProposal` records, and confirm it does not create gameplay saves
  or event logs.
- Test that narrative or dialogue state changes require structured patch
  proposals.
- Test SQLite provenance with `.venv/bin/pytest tests/test_sqlite_provenance.py`
  when prompt, model-output, proposal-status, accepted narrative, or event-link
  storage changes.
