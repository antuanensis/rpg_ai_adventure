# Spec: Offline Visual Proposal Contract

## Status

Active initial implementation.

## Purpose

Prepare point-and-click image generation without giving image models authority
over gameplay state.

## Scope

This slice creates offline visual proposal artifacts for accepted worlds. It
covers room, exit, entity, item, NPC, and puzzle visual prompts, plus hotspot
references that point back to stable world IDs.

## Proposed Design

Visual generation remains a proposal pipeline:

- input: an accepted `WorldContract` plus a visual request
- output: prompt artifacts and optional generated asset metadata
- validation: every visual target and hotspot reference must resolve to a
  stable room, entity, item, NPC, puzzle, or exit ID in the accepted world
- storage: artifacts live under `generated/` or `scratch/`
- authority: visual proposals cannot create sessions, events, rule effects, or
  new gameplay IDs

The first implementation stores visual prompts and validation reports only.
Actual image generation can be added later behind the same artifact boundary.

## Data Models / Interfaces

Implemented models in `backend.models.generation`:

- `VisualGenerationRequest`: request ID, world ID, seed, style, tone, and
  constraints
- `VisualTargetProposal`: target ID, target type, generated prompt, negative
  prompt, optional model/raw-output/asset metadata, and hotspots
- `VisualHotspotReference`: clickable hotspot metadata that resolves to a stable
  world ID
- `VisualProposalArtifact`: one request plus one or more visual targets

Validation is implemented with `validate_visual_proposal_artifact`. It checks
that the artifact targets the accepted world and that every visual target and
hotspot reference resolves to an existing stable world ID with the expected
kind. `GenerationArtifactStore.write_visual_proposal_artifact` stores reviewable
visual proposal JSON without creating gameplay saves or events.

## Testing Plan

- valid visual targets resolve against an accepted world
- unknown room/entity/item/hotspot IDs are rejected
- visual artifacts do not create gameplay saves or events
- generated prompt artifacts are reviewable without image-model dependencies

## Non-Goals

- runtime image generation during play
- SAM/SAM2 hotspot detection
- ComfyUI integration
- adding generated assets to permanent gameplay state
