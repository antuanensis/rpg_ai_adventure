# Done

## 2026-06-05

- Implemented the deterministic CLI backend skeleton.
- Added strict Pydantic schemas, event sourcing, rule resolution, validators,
  JSON persistence, CLI play, and tests.
- Authored and validated the gothic manor example world.
- Added the offline world-generation proposal pipeline with artifact provenance.
- Documented JSON persistence and offline proposal boundaries in ADRs.

## 2026-06-11

- Created canonical project docs, task tracking, testing docs, spec template,
  ADR template, and updated AGENTS.md using the `repo-init-os` workflow.

## 2026-06-12

- Reconciled `docs/docs_suggested_structure.md` with the canonical docs layout
  and clarified that current task tracking lives in `docs/tasks/`.
- Added generated-attempt review tooling, generated-world quality warnings,
  prompt fixtures, a local-command wrapper example, richer CLI debug output, and
  an offline visual proposal spec/ADR.
- Added layered LLM proposal doctrine, runtime patch/narrative/dialogue/prompt
  context models, proposal validators, JSON artifact storage helpers, and an
  Ollama JSON-mode adapter.
- Switched the Ollama adapter to JSON mode, improved Ollama HTTP error
  reporting, and ran the first `llama3:latest` offline world proposal trial.
- Added staged initial-world prompt-pack models and `tools/plan_world_generation.py`
  so local LLM trials can generate smaller fixed-format world pieces before
  final `WorldContract` assembly.

## 2026-06-15

- Completed the staged local-model generation trial for
  `request_staged_llama3_001` through final assembly and deterministic
  `WorldContract` parsing.
- Stored stage 4-6 prompts and outputs under
  `generated/request_staged_llama3_001_stage_outputs/`.
- Stored the final rejected raw-file attempt under
  `generated/attempt_request_staged_llama3_001_assembly/`.
- Tightened staged prompt examples so assembly examples use concrete
  schema-valid values, `rules` stays a list of strings, endings include required
  descriptions, and event examples use `DOOR_UNLOCKED`.
- Regenerated the staged prompt pack and reran the staged trial into
  `generated/request_staged_llama3_001_retry_outputs/`; the retry progressed
  past `WorldContract` parsing and failed at deterministic world validation.
- Reran only final assembly with the preserve-prior-stage instruction. The
  resulting proposal duplicated `ending_escape` and was rejected at
  `WorldContract` parsing, confirming that deterministic assembly is safer than
  further prompt-specific retries.

## 2026-06-18

- Added dependency-free deterministic staged assembly via
  `backend/generation/staged_assembly.py` and `tools/assemble_staged_world.py`.
- The assembler combines accepted `world_brief`, `map`, `cast_and_objects`,
  `puzzles_and_quests`, and `rules_and_endings` JSON into one raw
  `WorldContract` proposal for validation through the existing generation
  pipeline.
- Added validator regression fixtures under `backend/examples/invalid_worlds/`
  for missing exit targets, impossible locks, and unsatisfied ending
  dependencies.
- Added `backend/generation/repair_prompts.py` and
  `tools/plan_world_repair.py` to create focused repair prompts from rejected
  parsed generation attempts without accepting or mutating proposal data.
- Added `tools/review_world_patch.py` to accept or reject
  `WorldPatchProposal` JSON records against an accepted world and optional
  event history without creating gameplay saves or events.
- Implemented initial visual proposal artifact contracts and validation from
  `docs/specs/visual_proposal_contract.md`, including storage helpers that do
  not create gameplay saves or events.
- Added optional SQLite-backed provenance storage for prompt context plans,
  model outputs, proposal statuses, accepted narrative records, and links to
  existing committed events.
