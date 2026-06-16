# World Generation Prompt Fixture

## Purpose

Use this fixture when testing local or hosted LLM wrappers for initial world
generation. The preferred path is staged: generate smaller JSON proposals for
world brief, map, cast/objects, puzzles/quests, rules/endings, and final
assembly instead of asking a model to produce a full `WorldContract` in one
shot.

The executable prompts are built by `backend/generation/prompts.py`; this
document records the intended contract for humans, agents, and wrapper authors.

## Wrapper Contract

A local model wrapper must:

- read the full prompt from stdin
- write only the requested stage JSON to stdout
- write diagnostics to stderr if needed
- avoid API keys, sessions, saves, event logs, image data, or gameplay state
- exit non-zero when the model call fails

For final assembly, the existing subprocess adapter treats stdout as untrusted
proposal text. The generation pipeline then parses, validates, stores
artifacts, and accepts or rejects the proposal.

## Preferred Staged Flow

Create a prompt pack first:

```bash
.venv/bin/python tools/plan_world_generation.py \
  --request-id request_staged_llama3_001 \
  --seed 123 \
  --tone gothic \
  --tone inspectable \
  --room-count 6 \
  --output generated/request_staged_llama3_001_prompt_pack.json \
  --prompt-dir generated/request_staged_llama3_001_prompts
```

Run the stage prompts in order:

1. `01_world_brief.txt`
2. `02_map.txt`
3. `03_cast_and_objects.txt`
4. `04_puzzles_and_quests.txt`
5. `05_rules_and_endings.txt`
6. `06_assembly.txt`

Use the Ollama JSON-mode helper for each prompt. For stage 1:

```bash
.venv/bin/python tools/run_ollama_prompt.py \
  --model llama3:latest \
  --seed 123 \
  --prompt-file generated/request_staged_llama3_001_prompts/01_world_brief.txt \
  --output generated/request_staged_llama3_001_stage_outputs/01_world_brief.json
```

For stages after the first, paste accepted prior-stage JSON into the
`PRIOR_STAGE_JSON` section before calling the model. The final assembly output
must be a bare `WorldContract` JSON object. Save that final JSON first, for
example as `scratch/request_staged_llama3_001_world.json`, then pass it to the
existing validation path:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id request_staged_llama3_001 \
  --seed 123 \
  --raw-output-file scratch/request_staged_llama3_001_world.json
```

The one-shot prompt remains available for compatibility and regression tests,
but local models should start with the staged prompt pack.

## Example Commands

Deterministic wrapper smoke test:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id request_wrapper_smoke \
  --seed 123 \
  --local-command ".venv/bin/python tools/local_model_echo_world.py"
```

One-shot local Ollama JSON-mode trial:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id request_ollama_llama3_001 \
  --seed 123 \
  --tone gothic \
  --tone inspectable \
  --room-count 6 \
  --ollama-model llama3:latest
```

If Llama3 produces malformed or weak one-shot JSON, prefer the staged prompt
pack before changing models. A schema-heavy local model such as
`qwen2.5-coder:latest` remains a useful fallback.

Real local or hosted wrapper shape:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id request_first_model_trial \
  --seed 123 \
  --tone gothic \
  --tone inspectable \
  --local-command "path/to/model-wrapper --model model-name"
```

Review generated attempts afterward:

```bash
.venv/bin/python tools/review_generation_attempts.py generated
```

## Acceptance Boundary

Accepted worlds are still only proposal artifacts until a human or future
curation step chooses to use `accepted_world.json` as a world file. Rejected or
malformed attempts must never create saves or append gameplay events.
