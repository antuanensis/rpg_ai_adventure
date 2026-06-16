# Data Model

## Core Contracts

Core persistent structures live in `backend/models/schemas.py`.

The important model families are:

- world structure: rooms, exits, entities, items, NPCs, containers, puzzles,
  quests, endings, and interaction rules
- gameplay state: session, player state, inventory, solved puzzles, discovered
  clues, triggered endings
- commands and results: action requests, action results, available actions
- event sourcing: event records and event payloads
- generation: request metadata, proposal attempts, parsed worlds, validation
  results, and provenance artifacts

## ID Rules

Use stable string IDs for all durable objects. Do not use display names as
identifiers.

Examples:

- `room_foyer`
- `item_rusted_key`
- `npc_housekeeper`
- `puzzle_chapel_bell`
- `quest_escape_manor`

## Extension Rules

Setting-specific dynamic data is allowed only through controlled extension
fields. Do not promote arbitrary generated JSON keys into permanent schema
without a spec and, when architectural, an ADR.
