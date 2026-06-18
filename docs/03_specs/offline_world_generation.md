# Offline World Generation Proposal Pipeline

## Status

Implemented initial proposal infrastructure on 2026-06-05.

## Purpose

Allow local or future remote models to propose complete static world contracts
without giving models authority to mutate gameplay state.

The generation path is offline and pre-play. It produces artifacts that can be
inspected, accepted, or rejected before a player session begins. One-shot
`WorldContract` generation is supported, but staged generation is now the
preferred LLM workflow because even strong models can struggle to emit a full
valid world contract in one response.

## Scope

The pipeline supports:

- generation request metadata
- prompt construction from deterministic constraints
- staged prompt-pack construction for brief, map, cast/object, puzzle/quest,
  rule/ending, and final assembly outputs
- deterministic assembly of accepted staged JSON into a raw `WorldContract`
  proposal
- repair-prompt planning from rejected attempt artifacts
- raw model output capture
- JSON parsing into `WorldContract`
- deterministic world validation
- provenance artifact storage under `generated/`
- accepted-world output only when validation passes
- rejected-attempt records when parsing or validation fails

The current code includes a subprocess local-model adapter, but tests use fake
deterministic adapters. No OpenAI, ComfyUI, SAM, RAG, image generation, or
runtime freeform action interpretation is included.

## Data Boundary

Generation artifacts may include:

- request metadata
- prompt text
- raw model output
- parsed input JSON
- validation report
- accepted world JSON
- attempt summary

Generation artifacts must not include gameplay sessions or event logs. A model
proposal becomes playable only after it is parsed as a `WorldContract` and
accepted by `validate_world`.

## Developer Tool

Use `tools/generate_world.py` for offline experiments:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id world_000001 \
  --seed 123 \
  --raw-output-file scratch/model_output.json
```

For local model experiments, provide a command that reads the prompt from stdin
and writes JSON to stdout:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id world_000002 \
  --seed 123 \
  --local-command "path/to/local-model-wrapper"
```

For a dependency-free wrapper smoke test:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id request_wrapper_smoke \
  --seed 123 \
  --local-command ".venv/bin/python tools/local_model_echo_world.py"
```

For an Ollama JSON-mode trial:

```bash
.venv/bin/python tools/generate_world.py \
  --request-id request_ollama_llama3_001 \
  --seed 123 \
  --tone gothic \
  --tone inspectable \
  --room-count 6 \
  --ollama-model llama3:latest
```

For the preferred staged prompt flow:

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

Run the stage prompts in order with a local or hosted model. The final assembly
stage should emit a bare `WorldContract` object. Save that JSON to a local file,
then validate it through `tools/generate_world.py --raw-output-file`.

If model-authored final assembly copies examples, drops accepted arrays, or
duplicates data, assemble the accepted stage files deterministically instead:

```bash
.venv/bin/python tools/assemble_staged_world.py \
  --stage-dir generated/request_staged_llama3_001_retry_outputs \
  --output scratch/request_staged_llama3_001_assembled.json

.venv/bin/python tools/generate_world.py \
  --request-id request_staged_llama3_001_assembled \
  --seed 123 \
  --tone gothic \
  --tone inspectable \
  --room-count 6 \
  --raw-output-file scratch/request_staged_llama3_001_assembled.json
```

The deterministic assembler performs only shallow stage-key checks. Pydantic
parsing and `validate_world` remain the acceptance boundary.

For Ollama, prefer the JSON-mode prompt helper over `ollama run` so CLI progress
text or conversational prefixes do not contaminate stdout:

```bash
.venv/bin/python tools/run_ollama_prompt.py \
  --model llama3:latest \
  --seed 123 \
  --prompt-file generated/request_staged_llama3_001_prompts/01_world_brief.txt \
  --output generated/request_staged_llama3_001_stage_outputs/01_world_brief.json
```

Review stored attempts:

```bash
.venv/bin/python tools/review_generation_attempts.py generated
```

Create a focused repair prompt from a rejected parsed attempt:

```bash
.venv/bin/python tools/plan_world_repair.py \
  --attempt-dir generated/attempt_request_staged_llama3_001_retry_assembly \
  --output scratch/request_staged_llama3_001_retry_repair_prompt.txt
```

Feed the repair prompt to a local or hosted model, save the repaired JSON as a
bare complete `WorldContract`, and validate it again with
`tools/generate_world.py --raw-output-file`. The repair prompt is advisory only;
it does not mutate or accept the proposal.

## Definition of Done

- valid fake model output is accepted and saved as `accepted_world.json`
- invalid JSON is rejected with parse errors
- schema-valid but world-invalid JSON is rejected with validator errors
- rejected attempts do not create accepted playable worlds
- generation attempts store provenance metadata
- generation attempts can be reviewed without creating gameplay saves or events
- generation code does not append gameplay events
- pytest covers accepted and rejected proposal paths
