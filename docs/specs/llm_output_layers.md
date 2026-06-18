# Spec: LLM Output Layers

## Status

Active.

## Purpose

Give the original generative-adventure vision a typed architecture: LLMs may
create worlds, patches, narrative text, dialogue, prompts, and visual plans, but
each output layer remains proposal data until deterministic validation accepts
it.

## LLM Output Layers

### Layer 1: Initial World Contract

The model proposes an initial world before play starts. Full-world one-shot
generation is allowed as a compatibility path, but the preferred path is staged:

1. world brief
2. room map
3. cast and objects
4. puzzles and quests
5. rules and endings
6. final `WorldContract` assembly

Each stage has a fixed expected JSON format and uses only accepted prior stage
outputs as context. The final assembly stage still produces one complete
`WorldContract` containing rooms, items, NPCs, quests, endings, locks,
requirements, puzzles, rules, tone, forbidden content, and story objectives.

Current status: one-shot generation is implemented through the offline
generation pipeline. Staged prompt packs are implemented as the preferred local
LLM planning surface. Deterministic piece assembly is available through
`tools/assemble_staged_world.py`, and rejected parsed attempts can be converted
into focused repair prompts with `tools/plan_world_repair.py`; automated staged
execution remains a future slice.

Use `tools/plan_world_generation.py` to create the staged prompt pack:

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

### Layer 2: Runtime World Patch Proposal

The model proposes a `WorldPatchProposal`, never a direct mutation. Patch
operations can suggest bounded additions or state-relevant changes such as room
details, item lore, clue introductions, NPC attitude shifts, optional
objectives, or threat-state changes.

Validation requirements:

- target the active world ID
- anchor each operation to an existing stable world ID
- require satisfied event history when the patch depends on prior play
- use only allowed proposal event types
- keep new IDs distinct from existing world IDs

Use `tools/review_world_patch.py` to review a patch proposal against an
accepted world and optional event-history JSON:

```bash
.venv/bin/python tools/review_world_patch.py \
  backend/examples/gothic_manor_world.json \
  scratch/world_patch_proposal.json \
  --events-file scratch/prior_events.json \
  --output scratch/world_patch_review.json
```

An accepted review means only that the proposal satisfies the current proposal
contract. It must not be converted into gameplay events or permanent state
without deterministic runtime rules and provenance.

### Layer 3: Narrative And Dialogue Output

The model proposes `NarrativeResponse` or `DialogueTurnProposal` records.
Verbose prose is allowed, but any implied state change must include an attached
`WorldPatchProposal`.

Examples:

- allowed: descriptive text about a room with no state implication
- allowed: dialogue plus a structured NPC attitude patch
- rejected: prose saying an NPC becomes hostile without a structured patch

### Layer 4: Prompt And Context Plans

Prompt construction is explicit through `PromptContextPlan`. Prompts can be
created at world generation or dynamically from current room, event history,
known clues, NPC memory, tone, and model preferences.

Every prompt and response should be stored with provenance.

### Layer 5: Visual Proposal Output

Visual prompt artifacts and hotspot proposals must reference stable IDs from an
accepted world. Image generation cannot create authoritative gameplay IDs,
rooms, items, exits, or events.

Initial models and validation are implemented as `VisualProposalArtifact` and
`validate_visual_proposal_artifact`. See `visual_proposal_contract.md`.

## Provider Strategy

Local/free testing is the default. Missing libraries or local services are not a
reason to choose a weaker design. Agents should research the best current option
for the task, document tradeoffs, and leave installation to the user when a new
tool is justified.

Current defaults:

- subprocess wrapper: universal fallback for any model command
- Ollama adapter: first preferred local JSON-mode path, with Pydantic and world
  validators as the acceptance boundary
- llama.cpp: stricter lower-level fallback for grammar or JSON-schema decoding
- Instructor/PydanticAI: deferred until retries, provider portability,
  observability, evals, or richer agent workflows justify them

References:

- Ollama structured outputs: https://docs.ollama.com/capabilities/structured-outputs
- llama.cpp grammars: https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md
- PydanticAI output handling: https://pydantic.dev/docs/ai/core-concepts/output/
- Instructor structured extraction: https://python.useinstructor.com/

## Persistence Plan

JSON artifacts remain the readable proposal store. SQLite-backed provenance is
available for model calls, prompts, raw outputs, proposal status, accepted
narrative records, and event links. It is optional and does not replace JSON
world files or gameplay saves.

Add vector or graph storage only when retrieval and consistency queries outgrow
SQLite.

## Testing Plan

- validate initial world JSON as `WorldContract`
- reject malformed, schema-invalid, and world-invalid output
- validate world patch proposals against active world IDs and event history
- reject narrative or dialogue state changes without structured patches
- store prompts and LLM outputs without creating gameplay saves or events
- keep gothic manor validation and scripted playthrough passing
