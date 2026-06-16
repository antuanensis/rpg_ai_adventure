# Gothic Manor Validation Notes

The example world must pass:

```bash
.venv/bin/python tools/validate_world.py backend/examples/gothic_manor_world.json
```

The deterministic playthrough must pass:

```bash
.venv/bin/python tools/playthrough_world.py backend/examples/gothic_manor_world.json \
  --script backend/examples/gothic_manor_playthrough.json
```

Current invariants:

- all six rooms are reachable from `room_foyer`
- `exit_foyer_gallery` has a deterministic key rule
- `exit_chapel_crypt` is unlocked by `puzzle_chapel_bell`
- required quest events are reachable
- the ending room `room_crypt` is reachable
- the ending event `ENDING_TRIGGERED:ending_seal_manor` is achievable through
  deterministic play
