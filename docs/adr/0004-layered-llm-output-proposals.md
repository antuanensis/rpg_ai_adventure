# ADR 0004: Layered LLM Output Proposals

## Status

Accepted on 2026-06-12.

## Context

The original project vision expects LLMs to create content at several levels:
complete worlds, items, locations, NPCs, dynamic story changes, verbose
narration, conversations, prompt plans, and eventually visual generation inputs.
The deterministic backend currently supports complete offline world proposals,
but runtime mutation and conversation-driven consequences would be dangerous if
model text directly changed game state.

## Decision

Represent LLM output as layered typed proposals:

- staged initial world generation prompts for world brief, map,
  cast/objects, puzzles/quests, rules/endings, and final `WorldContract`
  assembly
- `WorldPatchProposal` for runtime bounded content or state proposals
- `NarrativeResponse` and `DialogueTurnProposal` for prose and conversations
- `PromptContextPlan` for explicit prompt inputs
- visual proposal artifacts for image and hotspot planning

Only deterministic validators and rule/event code may turn a proposal into
permanent gameplay state. Prose that implies state change must include a
structured patch proposal.

One-shot `WorldContract` proposals remain useful for fixtures and compatibility,
but staged prompt packs are the preferred LLM path because full-world JSON is
too brittle for local models and still risky for stronger hosted models.

## Alternatives Considered

- Let runtime LLM prose mutate state directly. Rejected because it would bypass
  event sourcing, validation, and replayability.
- Keep only full-world one-shot generation. Rejected because initial world
  generation needs smaller fixed-format outputs, and the original vision needs
  dynamic story development over time.
- Add an agent framework immediately. Deferred until contracts, tests, and
  local structured-output trials prove the simpler adapter model insufficient.

## Consequences

Benefits:

- preserves the original creative ambition without sacrificing state authority
- creates a path from offline worlds to dynamic story evolution
- makes prompts, raw outputs, accepted text, rejected text, and state proposals
  inspectable
- lets local models, Ollama, llama.cpp, hosted APIs, Instructor, or PydanticAI
  plug in behind the same contracts

Costs:

- runtime generation requires an extra validation and persistence layer
- prose and state changes are intentionally separated
- SQLite provenance is needed before dynamic runtime generation becomes serious

## Follow-Up Tasks

- Run the first Ollama or local-wrapper world-generation trial.
- Use staged prompt packs for the next Llama3 world-generation retry.
- Add an automated staged runner or deterministic stage-output assembler once
  the prompt pack produces useful local model outputs.
- Add SQLite provenance before runtime narrative/dialogue generation.
- Build acceptance tools for `WorldPatchProposal` records.
- Add eval fixtures for narrative and dialogue proposal safety.
