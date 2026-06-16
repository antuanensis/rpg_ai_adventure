# Active Tasks

## Current Focus

Harden the deterministic CLI MVP and safe offline world-generation boundary
before adding runtime AI or graphical clients. The staged local-model trial
showed that model-authored final assembly is unreliable even after prompt
tightening: one retry reached deterministic world validation, while the
preserve-prior rerun duplicated example ending data and failed parsing. The next
safe step is deterministic assembly of already accepted stage JSON.

## In Progress

- [ ] Add a small deterministic staged-output assembler that combines accepted
  `world_brief`, `map`, `cast_and_objects`, `puzzles_and_quests`, and
  `rules_and_endings` JSON into one raw `WorldContract` proposal.

## Blocked

- [ ] None.

## Next Safe Task

Create a minimal assembly tool or backend helper that reads the five staged JSON
files, maps brief metadata plus stage arrays into the `WorldContract` shape, and
then validates the assembled raw proposal through `tools/generate_world.py
--raw-output-file`. Keep it model-agnostic and dependency-free.
