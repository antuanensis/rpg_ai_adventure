# Spec: Offline Visual Proposal Contract

## Status

Draft.

## Purpose

Prepare point-and-click image generation without giving image models authority
over gameplay state.

## Scope

This future slice should create offline visual proposal artifacts for accepted
worlds. It should cover room, entity, and item visual prompts, plus hotspot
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

The first implementation should store visual prompts and validation reports
only. Actual image generation can be added later behind the same artifact
boundary.

## Data Models / Interfaces

The future interface should include:

- visual request metadata: request ID, world ID, seed, style/tone constraints
- visual targets: target ID, target type, generated prompt, negative prompt
- hotspot references: stable target IDs for clickable areas
- validation outcome: errors and warnings
- provenance: prompt text, model name if used, raw output or asset path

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
