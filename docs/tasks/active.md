# Active Tasks

## Current Focus

Harden the deterministic CLI MVP and safe offline world-generation boundary
before adding runtime AI or graphical clients. The staged local-model trial
showed that model-authored final assembly is unreliable even after prompt
tightening: one retry reached deterministic world validation, while the
preserve-prior rerun duplicated example ending data and failed parsing. The next
safe step is to use deterministic assembly for staged outputs and let existing
validation report remaining world-design issues.

## In Progress

- [ ] None.

## Blocked

- [ ] None.

## Next Safe Task

Use `tools/assemble_staged_world.py` on future accepted stage outputs, validate
the assembled proposal through `tools/generate_world.py --raw-output-file`, and
use `tools/plan_world_repair.py` to create a focused repair prompt from rejected
attempt artifacts when deterministic validation reports content errors. The
current retry output still fails validation because generated rooms and event
dependencies are unreachable.

For runtime proposal groundwork, use `tools/review_world_patch.py` to validate
`WorldPatchProposal` JSON against an accepted world and optional event history.
Do not turn accepted patch proposals into gameplay events until persistence and
runtime authority rules are explicitly designed.

Before starting a new subsystem, review the current uncommitted hardening stack
and decide whether to run another staged generation repair trial, add reporting
for SQLite provenance records, or draft a new implementation-ready task.
