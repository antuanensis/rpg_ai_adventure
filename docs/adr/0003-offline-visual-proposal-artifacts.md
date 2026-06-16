# ADR 0003: Offline Visual Proposal Artifacts Before Image Generation

## Status

Accepted on 2026-06-12.

## Context

Labyrinth Engine is moving toward generated point-and-click adventures. The
backend already treats LLM world output as offline proposal data. Image
generation and hotspot detection have similar authority risks: an image model
could invent objects, exits, or clues that do not exist in deterministic world
state.

## Decision

Represent visual work as offline proposal artifacts before adding any runtime
image-generation integration.

Visual prompts, generated asset metadata, and hotspot proposals must reference
stable IDs from an accepted `WorldContract`. They may help present rooms,
entities, items, NPCs, exits, or puzzles, but they may not create gameplay
state, sessions, events, rule effects, or new authoritative IDs.

## Alternatives Considered

- Generate images directly during play. Rejected because it blurs presentation
  with gameplay authority and makes reproducibility harder.
- Add ComfyUI or SAM immediately. Rejected because the deterministic backend
  and proposal review loop still need to mature first.
- Store visual prompts in arbitrary `extensions` fields. Rejected as the first
  step because provenance and validation should be explicit.

## Consequences

Benefits:

- image generation can be tested without risking game-state mutation
- visual prompts and hotspots stay inspectable and reproducible
- future clients can map presentation assets back to deterministic world IDs

Costs:

- no live image generation yet
- an additional validation layer is needed before assets become useful
- prompt and asset provenance must be maintained alongside world artifacts

## Follow-Up Tasks

- Implement visual proposal artifact models and validation.
- Add a review command for visual prompts and hotspot references.
- Only then evaluate image model or ComfyUI integration.
