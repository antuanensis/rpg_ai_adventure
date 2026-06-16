# Gothic Manor Walkthrough

This walkthrough is the deterministic acceptance path for
`backend/examples/gothic_manor_world.json`.

## Commands

```text
go east
open desk
take key
inspect note
go west
go west
take clapper
go east
use key on door
go north
solve portrait eleanor
go east
talk to elias
use clapper on bell
go down
finish
```

The same path is stored as structured `ActionRequest` JSON in
`backend/examples/gothic_manor_playthrough.json`.

## Mechanical Path

- Open the rolltop desk in the library and acquire `item_tarnished_key`.
- Inspect the steward's note to discover `entity_steward_note`.
- Take `item_bell_clapper` from the conservatory.
- Use the tarnished key on the gallery door to emit `DOOR_UNLOCKED`.
- Solve `puzzle_portrait_name` with `eleanor`, which grants
  `item_mourning_locket`.
- Use the bell clapper on the chapel bell to solve `puzzle_chapel_bell` and
  unlock the crypt.
- Enter the crypt and finish the adventure at the black altar.

## Expected Ending

The final successful action emits `ENDING_TRIGGERED:ending_seal_manor` and
completes `quest_escape_manor`.
