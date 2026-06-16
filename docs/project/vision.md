# Project Vision

## One-Sentence Description

Labyrinth Engine is a deterministic adventure/RPG engine where AI can propose
strange playable worlds, but validators and event-sourced rules decide what
actually becomes game state.

## Problem / Opportunity

Generative games often become incoherent when models invent mechanics,
locations, or consequences at runtime. This project explores a stricter model:
AI acts as a procedural author inside a bounded engine that validates all
content and commits only deterministic events.

## Intended Users

- developers experimenting with AI-assisted game generation
- designers who want inspectable procedural adventure structures
- players interested in short replayable mystery or dungeon scenarios
- future agents maintaining the project across multiple sessions

## Core Use Cases

- load and validate a static adventure world
- play a deterministic text adventure from a CLI
- save and replay gameplay from an event log
- inspect world validation and scripted playthrough results
- generate offline world proposals and reject invalid model output safely
- later, present the same deterministic backend through a graphical client

## Success Criteria

- the example world remains playable and test-covered
- every permanent gameplay mutation is represented as an event
- invalid authored or generated worlds fail with useful diagnostics
- generated content stores provenance and cannot silently become game state
- future features start from specs, tasks, and tests rather than chat memory

## Constraints

- deterministic backend first
- no runtime LLM authority over state
- no graphics or Godot client until backend authority is stable
- no casual dependency growth
- generated artifacts belong under `generated/` or `scratch/`

## Current Assumptions

- JSON persistence is enough for the CLI MVP.
- Python plus Pydantic is the right core stack for schemas and validation.
- A small static example world is the regression anchor.
- Offline world generation is safer than runtime AI until validators mature.

## Non-Goals

- infinite open-world simulation
- freeform AI game-master state mutation
- D&D-scale combat simulation in the first milestone
- real-time image generation on every player action
- cloud deployment before the local prototype is solid
