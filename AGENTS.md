# AGENTS.md

# Labyrinth Engine - Agent Instructions

## Project Identity

Labyrinth Engine is a deterministic Python adventure/RPG engine for bounded
generative point-and-click or dungeon-crawler adventures.

The project thesis is simple: AI may propose content, but it is not the game
engine. Permanent gameplay state is changed only by schemas, validators, rules,
and committed events.

Inferred project type: game, CLI tool, backend library, AI/agent system,
research prototype, and product prototype.

## Current Phase

The current priority is the deterministic backend and CLI prototype.

Already present:

- Pydantic world/session/action/event schemas
- event-sourced state rebuilding
- deterministic rule resolution
- JSON world and save persistence
- static gothic manor example world
- validation and scripted playthrough tools
- offline AI world proposal pipeline with provenance and rejection records
- typed LLM-layer proposal contracts for runtime patches, narrative, dialogue,
  and prompt context plans
- a dependency-free Ollama HTTP adapter for local structured world proposals
- pytest coverage for the deterministic core and generation boundary

Next work should harden this foundation before adding a Godot client, runtime
LLM action interpretation, image generation, RAG, ComfyUI, combat, multiplayer,
or deployment infrastructure. The next AI-facing work is local structured
world-generation trials and proposal review, not freeform runtime authority.

## Core Principles

- The AI is not the game engine.
- Treat all model output as untrusted proposal data.
- Every meaningful state change must be represented as an event.
- Game state must be derivable from the initial session/world plus the ordered
  event log.
- Invalid worlds, proposals, or actions must fail loudly with useful errors.
- Prefer small, playable vertical slices over several unfinished systems.
- Keep the gothic manor example valid and playable as the regression anchor.
- Preserve project history in docs, tasks, ADRs, and devlog entries.

Only deterministic engine code may:

- mutate inventory
- move the player
- unlock doors
- damage, heal, or kill actors
- discover clues
- solve puzzles
- advance quests
- trigger endings
- write permanent events

LLMs may propose rooms, objects, NPCs, dialogue, lore, descriptions, image
prompts, puzzle ideas, and narration only after validation.

LLM output is layered proposal data:

- initial `WorldContract` proposals before play
- runtime `WorldPatchProposal` records during play
- `NarrativeResponse` and `DialogueTurnProposal` records for prose and dialogue
- `PromptContextPlan` records for explicit prompt construction
- visual prompt and hotspot proposals for later point-and-click presentation

Narrative or dialogue text that implies state change must include a structured
patch proposal. Prose alone never mutates state.

## Tech Stack

- Python 3.11+
- Pydantic 2 for schemas
- pytest for tests
- JSON files for the current CLI MVP persistence format
- standard-library HTTP for the current Ollama adapter
- Optional future stack: SQLite, FastAPI, Godot, ComfyUI, local or hosted LLMs,
  llama.cpp, Instructor, PydanticAI, vector retrieval, and graph tooling

Do not add future-stack dependencies until a documented task or ADR justifies
them.

## Repository Structure

Current code layout:

```text
backend/
  cli/          deterministic text CLI
  core/         validators, event log, state engine, rule engine, playthrough
  examples/     static example worlds and playthrough scripts
  generation/   offline proposal pipeline and model adapters
  models/       Pydantic contracts
  storage/      JSON persistence
docs/
  project/      current project identity, principles, roadmap, risks
  architecture/ current technical overview and data/persistence notes
  specs/        canonical specs index and templates
  adr/          canonical ADR index and template
  devlog/       canonical development log
  tasks/        active work, backlog, done list, Codex task template
  testing/      test strategy and regression plan
  00_project/   earlier detailed project dossier
  03_specs/     existing implemented specs
  04_adr/       existing accepted ADRs
  05_devlog/    existing development history
  09_examples/  example-world walkthrough and validation notes
tests/          pytest suite
tools/          validation, playthrough, and generation commands
```

The canonical folders (`docs/project`, `docs/architecture`, `docs/specs`,
`docs/adr`, `docs/devlog`, `docs/tasks`, `docs/testing`) are the front door for
future work. The numbered folders remain useful project history and detailed
source material.

## Development Workflow

Before implementing meaningful work:

1. Read this file.
2. Read `docs/tasks/active.md`.
3. Read relevant specs in `docs/specs/` and, when needed, existing detailed
   specs in `docs/03_specs/`.
4. Read relevant ADRs in `docs/adr/` and `docs/04_adr/`.
5. Inspect the current code and tests before changing behavior.
6. Identify the smallest safe implementation step.
7. Implement one coherent slice.
8. Add or update tests.
9. Run the most relevant checks.
10. Update docs, tasks, and devlog for meaningful changes.
11. Summarize what changed, what was validated, and what remains.

Do not start a second subsystem while an active task is still unfinished unless
the previous task is explicitly parked in `docs/tasks/active.md`.

## Testing Requirements

Every deterministic gameplay feature needs tests when practical.

Required coverage areas:

- schema validation
- world validation
- rule engine behavior
- event sourcing and replay
- inventory behavior
- room traversal
- containers and locks
- puzzle solving
- quest and ending completion
- invalid action rejection
- JSON persistence
- example world playthrough
- generation proposal acceptance and rejection

Useful commands:

```bash
.venv/bin/pytest
.venv/bin/python tools/validate_world.py backend/examples/gothic_manor_world.json
.venv/bin/python tools/playthrough_world.py backend/examples/gothic_manor_world.json --script backend/examples/gothic_manor_playthrough.json
.venv/bin/python -m backend.cli.play_cli backend/examples/gothic_manor_world.json
```

Do not claim behavior works unless it was actually checked. If validation is
skipped, explain why.

## Documentation Requirements

Use project memory deliberately:

- Update or create a spec for meaningful feature work.
- Update or create an ADR for architecture, persistence, dependency, schema, or
  AI-boundary decisions.
- Document dependency tradeoffs when choosing model providers, local runtimes,
  structured-output libraries, persistence layers, or agent frameworks.
- Update `docs/tasks/active.md`, `docs/tasks/backlog.md`, or
  `docs/tasks/done.md` when task status changes.
- Update the current devlog after meaningful implementation sessions.
- Update examples and validation docs when world schema or behavior changes.

Prefer canonical docs for new material:

- specs: `docs/specs/`
- ADRs: `docs/adr/`
- devlog: `docs/devlog/`
- tasks: `docs/tasks/`

When updating older numbered docs, keep them consistent or clearly note that a
canonical replacement supersedes them.

## Coding Standards

Write clear, boring, maintainable code.

Prefer:

- explicit names and stable string IDs
- small modules with typed interfaces
- Pydantic models for persistent or generated structures
- pure functions where practical
- deterministic behavior
- dependency injection for model clients
- clear validation errors
- reproducible seeds for generation experiments

Avoid:

- hidden global state
- silent exception handling
- broad rewrites unrelated to the task
- large untyped dictionaries for core contracts
- model calls buried inside rule logic
- direct mutation of state without events
- using display names as identifiers

Stable ID examples:

- `room_attic`
- `item_rusted_key`
- `npc_elias_crow`
- `puzzle_chapel_bell`
- `quest_escape_house`
- `event_000001`

## Dependency Policy

Do not add dependencies casually.

Before adding a dependency, research the best current solution for the task.
The fact that a library, model runtime, database, or local service is not
installed in the current environment is not a reason to reject it. Propose the
right tool, document the tradeoffs, and let the user approve and install what is
needed.

Also check whether the standard library or current stack is enough. If a
dependency materially affects architecture, runtime behavior, security,
distribution, persistence, or model integration, document the choice in a spec
or ADR.

Keep optional future integrations optional until the deterministic core needs
them.

## Security and Secrets

Never commit:

- API keys, tokens, credentials, or private certificates
- local model weights
- private datasets or personal data dumps
- generated copyrighted assets meant only for private experiments
- local `.env` files

Use `.env.example` for configuration examples. Store generated experiment
outputs under `generated/` or `scratch/`, not source directories, and preserve
provenance for AI outputs.

## What Agents Must Not Do

- Do not let LLM output directly mutate gameplay state.
- Do not let narrative or dialogue prose imply accepted state changes unless a
  structured proposal is validated and committed through deterministic rules or
  events.
- Do not bypass schemas, validators, rule checks, or event commits.
- Do not implement runtime freeform action interpretation before generated
  static worlds and proposal rejection are reliable.
- Do not build the Godot client before backend state authority is solid.
- Do not add ComfyUI, SAM, RAG, combat, multiplayer, or cloud deployment unless
  explicitly tasked and documented.
- Do not delete or overwrite substantial files without inspecting them first.
- Do not hide project status only in chat history.
- Do not rewrite working code merely to make it look different.

## How To Handle Uncertainty

If a choice is small and reversible, choose the smallest reasonable option and
document the assumption in the relevant task, spec, or devlog.

If a choice affects architecture, persistence, schemas, gameplay rules, AI
authority, security, or long-term maintainability, ask for clarification or
write an ADR before committing to it.

When in doubt, protect the deterministic state boundary and keep the game
playable.

## Definition of Done

A task is complete only when:

- the requested behavior or documentation exists
- changes fit the current architecture
- relevant tests were added or updated where practical
- relevant checks were run where possible
- docs were updated if behavior, architecture, commands, or project status
  changed
- task files and devlog were updated for meaningful work
- the gothic manor example still validates when affected
- no unrelated large refactors were introduced
- skipped validation and remaining risks are stated clearly
