# Project Dossier: Generative Dungeon Crawler / Point-and-Click RPG

## 1. Project Identity

Working title: **Labyrinth Engine**

This project is a generative dungeon crawler, point-and-click adventure, and RPG system where each new game creates a bounded, internally consistent adventure: setting, map, rules, NPCs, objects, puzzles, enemies, art direction, and victory conditions.

The goal is not to create a fully autonomous hallucination-based game. The goal is to create a deterministic game engine supported by generative AI. AI proposes content; the engine validates, stores, constrains, and executes it.

The first prototype should be small, serious, inspectable, and replayable: a short horror/dungeon mystery with approximately 6–10 rooms, 8–15 objects, 2–4 NPCs, 1–2 enemies, 2–3 puzzles, and one main ending plus optional failure states.

## 2. Core Design Thesis

The project should be built around the following principle:

**The AI is not the game master of reality. The deterministic state engine is.**

Generative AI may create:

* story premise
* room descriptions
* item lore
* NPC backgrounds
* puzzle ideas
* dialogue
* combat narration
* art prompts
* UI skins
* possible interactions
* environmental events

But only the game engine may:

* mutate inventory
* unlock doors
* damage characters
* advance quests
* mark clues as found
* kill NPCs
* end the game
* create permanent world facts

Every AI output must pass through schemas, validators, consistency checks, and a world-state commit layer.

## 3. Genre Definition

The intended game is a hybrid of:

* dungeon crawler
* point-and-click adventure
* tabletop RPG
* survival horror
* procedural roguelite
* AI-assisted story generator

The most useful references are not only Diablo or D&D, but also:

* Resident Evil: keys, locks, symbolic puzzles, route planning
* Silent Hill: psychological environmental storytelling
* Disco Elysium: internal state, dialogue, skill checks
* Planescape: Torment: metaphysical lore and NPC memory
* Myst: environmental puzzle logic
* Arkham Horror / Mansions of Madness: scenario-based mystery structure
* D&D solo adventure modules: bounded choice, dice resolution, stateful consequences
* old point-and-click games: explicit object affordances and inventory use

## 4. Critical Evaluation of the Initial Idea

The initial concept is strong, but several parts need to be disciplined.

The strongest idea is not “AI invents anything at any moment.” The strongest idea is “AI builds a playable adventure from a set of strict world contracts.”

The dangerous part is infinite freedom. If every object can have arbitrary keys, every NPC can invent new motives, and every room can generate arbitrary victory conditions, the game will collapse into incoherence. The solution is to allow controlled extensibility through schemas.

For example, an item can have a core schema shared by all settings:

```json
{
  "id": "item_rusted_key",
  "name": "Rusted Key",
  "type": "key",
  "description": "A corroded iron key with a red thread tied around its handle.",
  "tags": ["metal", "key", "old", "quest_item"],
  "durability": 12,
  "portable": true,
  "quest_relevance": "main",
  "lore": "It belonged to the first caretaker of the chapel."
}
```

A cyberpunk setting may extend it:

```json
{
  "required_implant": "neural_lockpick_v2",
  "encryption_level": 3,
  "black_market_value": 1200
}
```

A fantasy setting may extend it:

```json
{
  "magical_affinity": "necromantic",
  "curse_level": 2,
  "attunement_required": true
}
```

But the engine must know which keys are core, which are setting extensions, and which are forbidden hallucinations.

## 5. Recommended Technical Architecture

The project should be split into three major layers.

### Layer 1: Deterministic Game Client

Recommended engine: **Godot 4**, using either GDScript for speed of iteration or C# if the project wants stronger typing and larger software architecture.

Responsibilities:

* render rooms and UI
* display generated images
* maintain clickable regions
* send player actions to backend
* show dialogue, inventory, character sheet, map, logs
* play music and sound
* load cached generated assets
* never directly ask the LLM to mutate game state

The client should be thin at first. It should not contain the complex AI logic.

### Layer 2: Python AI/Game Backend

Recommended stack:

* Python
* FastAPI
* Pydantic
* SQLite for MVP
* optional Qdrant or Chroma for vector retrieval
* optional NetworkX or simple SQL graph tables before adding Neo4j
* OpenAI-compatible LLM client abstraction
* ComfyUI client abstraction
* LangGraph or a simpler custom orchestrator for agent workflows

Responsibilities:

* generate new game seeds
* create story bible
* create map graph
* create rooms
* create NPCs
* create objects
* create puzzles
* run validators
* maintain world state
* resolve player actions
* generate dialogue
* produce image prompts
* talk to ComfyUI
* query RAG/knowledge base
* persist all decisions

### Layer 3: Generative Content Pipeline

This layer contains all tools that produce or enrich content:

* LLM API models
* local LLMs
* embedding models
* vector search
* graph consistency checks
* ComfyUI workflows
* SAM/SAM2 segmentation
* optional object detectors
* optional speech/music generation later

This layer should be asynchronous and cache-heavy. The playable game should never depend on slow real-time generation for every click in the first prototype.

## 6. Core Architectural Rule: Event Sourcing

Every meaningful action should become a stored event.

Example:

```json
{
  "event_id": "evt_000142",
  "timestamp": "2026-06-05T12:00:00",
  "game_id": "game_001",
  "actor_id": "player",
  "event_type": "ITEM_ACQUIRED",
  "source_location": "room_attic",
  "target_id": "item_broken_radio",
  "payload": {
    "method": "opened_drawer",
    "previous_container": "object_oak_desk"
  }
}
```

This gives the project:

* save/load
* replay
* debugging
* consistency checks
* provenance
* player history
* future research analysis
* easier rollback when AI output is invalid

The game state should be rebuilt from initial world data plus committed events.

## 7. New Game Generation Pipeline

On each new game, the backend should create a complete “World Contract” before the player begins.

Generation stages:

1. **Seed selection**

   * genre
   * tone
   * visual style
   * difficulty
   * map size
   * puzzle density
   * combat density
   * surrealism level
   * allowed mechanics

2. **Story Bible generation**

   * premise
   * world rules
   * forbidden contradictions
   * central mystery
   * major factions
   * metaphysical rules
   * style guide
   * vocabulary guide

3. **Quest Graph generation**

   * main objective
   * alternate objectives
   * required clues
   * required items
   * locks and keys
   * NPC dependencies
   * possible endings

4. **Map Graph generation**

   * rooms
   * spatial links
   * locked paths
   * hidden paths
   * required traversal order
   * optional branches

5. **Entity generation**

   * items
   * NPCs
   * enemies
   * containers
   * doors
   * clues
   * machines
   * environmental hazards

6. **Puzzle generation**

   * puzzle type
   * required components
   * failure states
   * hints
   * solution validation
   * narrative justification

7. **Visual plan generation**

   * room art prompt
   * object placement
   * character reference prompts
   * UI skin prompt
   * lighting and palette

8. **Validation**

   * all required items reachable
   * all locks have keys
   * all quest-critical NPCs reachable
   * no impossible puzzle
   * no contradictory lore
   * endings are achievable
   * generated JSON matches schemas

9. **Asset generation**

   * room backgrounds
   * character portraits
   * object icons
   * UI textures
   * optional masks/clickable regions

10. **Playable start**

* only after a valid world package exists

## 8. MVP Scope

The first prototype should not attempt infinite procedural generation.

The MVP should be:

* one generated adventure per launch
* 6–10 rooms
* one setting, preferably gothic horror or weird dungeon
* no open-world yet
* no free-form combat at first
* deterministic inventory
* deterministic quest graph
* generated room images
* clickable object regions
* AI-generated descriptions and dialogue
* one main puzzle chain
* one ending
* one save file
* full debug inspector

The MVP objective could be:

“The player wakes in a decaying manor. To escape, they must discover the identity of a dead occupant, repair a ritual mechanism, and choose whether to seal or release the entity inside the house.”

This is small enough to build and rich enough to test the core idea.

## 9. Main Data Models

### GameSession

```json
{
  "game_id": "game_001",
  "seed": 123456,
  "created_at": "2026-06-05T12:00:00",
  "status": "active",
  "current_room_id": "room_entrance_hall",
  "player_id": "player",
  "world_contract_id": "world_001"
}
```

### WorldContract

```json
{
  "world_id": "world_001",
  "title": "The House Beneath the Chapel",
  "genre": "gothic_survival_horror",
  "tone": ["melancholic", "occult", "decayed", "uncanny"],
  "rules": [
    "The dead cannot lie, but they can omit.",
    "Mirrors show past versions of rooms.",
    "Iron objects resist possession."
  ],
  "forbidden_content": [
    "No science-fiction technology.",
    "No comedic NPCs.",
    "No modern firearms."
  ],
  "visual_style": {
    "palette": ["bone white", "dried blood", "mold green", "black iron"],
    "references": ["decayed chapel", "wet stone", "candlelit rooms"],
    "camera": "fixed point-and-click room perspective"
  }
}
```

### Room

```json
{
  "room_id": "room_attic",
  "name": "The Attic of Wet Feathers",
  "description": "A low attic where rainwater drips upward into the beams.",
  "room_type": "interior",
  "exits": [
    {
      "target_room_id": "room_upper_corridor",
      "locked": false
    }
  ],
  "entities": ["object_oak_desk", "item_broken_radio", "clue_childs_drawing"],
  "ambient_events": ["phone_rings_after_first_visit"],
  "art_asset_id": "asset_room_attic_bg",
  "click_regions": []
}
```

### Entity

All interactable things should inherit from a generic entity model.

```json
{
  "entity_id": "object_oak_desk",
  "name": "Oak Desk",
  "entity_type": "container",
  "description": "A heavy desk swollen by humidity.",
  "location_id": "room_attic",
  "visible": true,
  "portable": false,
  "tags": ["wood", "container", "old", "furniture"],
  "interactions": ["inspect", "open", "use_item_on"],
  "contains": ["item_rusted_key"],
  "state": {
    "opened": false,
    "locked": true
  }
}
```

### Item

```json
{
  "item_id": "item_rusted_key",
  "name": "Rusted Key",
  "item_type": "key",
  "description": "A corroded iron key with a red thread tied around its handle.",
  "portable": true,
  "stackable": false,
  "durability": 12,
  "tags": ["iron", "key", "quest_item"],
  "quest_relevance": "main",
  "usable_on": ["object_oak_desk", "door_chapel_crypt"],
  "lore": "It belonged to the first caretaker."
}
```

### NPC

```json
{
  "npc_id": "npc_elias_crow",
  "name": "Elias Crow",
  "role": "unreliable_guide",
  "location_id": "room_chapel",
  "alive": true,
  "hostile": false,
  "background": "Former caretaker of the chapel.",
  "motivation": "Wants the player to seal the entity, but hides his responsibility.",
  "knowledge": [
    "knows_about_crypt",
    "knows_about_missing_bell_clapper"
  ],
  "secrets": [
    "caused_the_original_ritual_failure"
  ],
  "dialogue_style": "short, evasive, archaic",
  "quest_relevance": "main"
}
```

### QuestGoal

```json
{
  "goal_id": "goal_escape_house",
  "description": "Escape the house by repairing the chapel mechanism.",
  "required_events": [
    "ITEM_ACQUIRED:item_rusted_key",
    "CLUE_DISCOVERED:clue_childs_drawing",
    "PUZZLE_SOLVED:puzzle_chapel_bell",
    "LOCATION_REACHED:room_crypt"
  ],
  "ending_trigger": {
    "type": "room_action",
    "room_id": "room_crypt",
    "action": "activate_ritual_mechanism"
  }
}
```

### InteractionRule

```json
{
  "rule_id": "rule_unlock_oak_desk",
  "trigger": {
    "action": "use_item_on",
    "actor": "player",
    "item_id": "item_rusted_key",
    "target_id": "object_oak_desk"
  },
  "conditions": [
    {
      "type": "entity_state_equals",
      "entity_id": "object_oak_desk",
      "key": "locked",
      "value": true
    }
  ],
  "effects": [
    {
      "type": "set_entity_state",
      "entity_id": "object_oak_desk",
      "key": "locked",
      "value": false
    },
    {
      "type": "emit_event",
      "event_type": "CONTAINER_UNLOCKED"
    }
  ],
  "narration_prompt": "Describe the desk lock giving way with a damp metallic sound."
}
```

## 10. Clickable Object Detection

There are two possible strategies.

### Strategy A: Generated metadata first

The room generator decides which objects exist and where they are. The visual generator then creates the background according to that layout. Click regions are derived from known object placements.

This is better for consistency.

### Strategy B: Image detection first

A generated or imported scene image is analyzed by segmentation/object-detection tools. The AI proposes what can be clicked. The engine creates candidate interactables.

This is more magical but less reliable.

### Recommended approach

Use a hybrid approach:

1. The room generator creates a list of intended entities.
2. The visual generator creates the room image.
3. SAM/SAM2 or another segmentation model identifies regions.
4. The LLM matches visual regions to intended entities.
5. The validator rejects unknown critical objects unless the world model accepts them.
6. The editor/debug tool allows manual correction.

For the MVP, clickable regions can be manually approximated or generated from simple rectangles. Do not block the project on perfect visual segmentation.

## 11. RAG and Graph Memory

The project should use two kinds of memory.

### Vector RAG

Used for:

* style references
* lore chunks
* previous generated descriptions
* genre examples
* public-domain literary inspiration
* setting bible passages
* NPC memories
* room descriptions

Queries:

* “Generate a room in the style of this world.”
* “What has already been established about the chapel?”
* “How does Elias Crow speak?”
* “Which objects are associated with the ritual?”

### Graph memory

Used for hard consistency:

* NPC A knows secret X
* item Y unlocks door Z
* room A connects to room B
* clue C implies suspect D
* quest Q requires event E
* object O is inside container C
* faction F hates faction G

The graph layer should answer questions like:

* Is this object reachable?
* Is this NPC alive?
* Does the player know this clue?
* Can this door be opened?
* Is this puzzle solvable?
* Is this ending currently valid?

For the MVP, use SQLite tables and simple graph traversal in Python. Add a real graph database later only if necessary.

## 12. Agentic Generation Design

The agent system should be used during generation and controlled runtime moments, not constantly.

Suggested agents:

### World Architect

Creates:

* premise
* genre
* tone
* world rules
* forbidden contradictions
* high-level story arc

### Quest Designer

Creates:

* main quest
* optional quests
* ending conditions
* key/clue dependencies
* puzzle chain

### Map Designer

Creates:

* room graph
* locked paths
* optional branches
* required progression

### Room Director

Creates:

* room description
* objects
* enemies
* ambience
* local events

### NPC Writer

Creates:

* NPC background
* motives
* secrets
* dialogue style
* knowledge boundaries

### Puzzle Designer

Creates:

* puzzle logic
* required objects
* clue placement
* hints
* failure conditions

### Visual Director

Creates:

* image prompts
* ComfyUI workflow parameters
* character reference prompts
* lighting and palette constraints

### Rules Referee

Checks whether a proposed action is legal under the game rules.

### Continuity Critic

Rejects contradictions, impossible locks, inconsistent NPC knowledge, or objects that violate the setting.

### Safety/IP Critic

Rejects direct copying from copyrighted works, living artists, or protected franchises if the game is intended for release. For personal learning, references can be used privately, but the project should avoid producing directly derivative assets or text if it may later be distributed.

## 13. Player Action Resolution

Every player action should follow this pipeline:

1. Client sends action:

   * inspect object
   * pick up item
   * talk to NPC
   * use item on target
   * move to room
   * attack
   * cast spell
   * hack device
   * solve puzzle

2. Backend loads current state.

3. Backend checks deterministic rules.

4. If the action is simple, resolve without LLM.

5. If narration is needed, ask LLM for flavor text only.

6. If the action is ambiguous, ask the rules referee to classify intent.

7. Validator converts the result into legal state changes.

8. Commit event.

9. Return updated state and narration to client.

The LLM should not be allowed to directly say: “The player now has the key.” It may propose that result, but the state engine must create the inventory event.

## 14. Combat System

Combat is risky because open-ended AI combat can become unfair, inconsistent, or impossible to balance.

Use three phases.

### Phase 1: No combat or minimal combat

For the MVP, combat can be avoided or reduced to simple danger checks.

Example:

* enemy blocks room
* player can hide, distract, flee, use item
* failure causes damage or death
* no full tactical combat yet

### Phase 2: Deterministic RPG combat

Add a small D&D-inspired system:

Stats:

* Body
* Mind
* Spirit
* Reflex
* Will

Derived values:

* health
* stress
* armor
* initiative

Actions:

* attack
* defend
* use item
* cast ability
* flee
* talk
* interact with environment

Resolution:

* roll d20 + stat modifier
* compare to difficulty class
* apply deterministic effects
* LLM narrates only after result is known

### Phase 3: AI-assisted freeform combat

Later, allow the player to write actions like:

“I throw the oil lamp at the wet curtains and try to blind the corpse knight with fire.”

Pipeline:

1. LLM parses intent.
2. Engine maps intent to known verbs and objects.
3. Rules referee determines possible checks.
4. Dice/calculator resolves outcome.
5. Engine applies effects.
6. LLM narrates outcome.

The key is that AI interprets, but dice and rules decide.

## 15. Dynamic Rules and Schemas

Dynamic JSON is a strong idea, but it must be implemented as a schema registry.

There should be:

* core schemas
* setting extension schemas
* generated rule packs
* validators
* migration rules
* forbidden keys
* debug inspection

Example:

```json
{
  "rule_pack_id": "cyberpunk_occult_v1",
  "allowed_item_extensions": [
    "encryption_level",
    "required_implant",
    "network_access",
    "illegal_market_value"
  ],
  "allowed_npc_extensions": [
    "corporate_affiliation",
    "implant_list",
    "wanted_level"
  ],
  "forbidden_mechanics": [
    "divine_magic",
    "medieval_feudal_titles"
  ]
}
```

Do not let the LLM invent arbitrary permanent keys during gameplay. It may propose keys, but only the schema registry may approve them.

## 16. Procedural Map Generation

The user’s idea of a blank matrix that expands as the player advances is good, but it should not be purely unconstrained.

Recommended progression:

### MVP

Generate the full map graph at new game start, but reveal rooms gradually.

This allows:

* solvable quest graph
* valid key placement
* reachable endings
* consistent room art
* less runtime latency

### Later

Generate branches dynamically using frontier nodes.

A frontier node is an unexplored exit that can spawn a new room if:

* it does not break the quest graph
* it respects biome/theme rules
* it does not create impossible locks
* it does not exceed map budget
* it preserves pacing

### Map representation

Use a graph, not only a matrix.

A matrix is useful for spatial layout. A graph is better for game logic.

```json
{
  "room_id": "room_chapel",
  "coordinates": [2, 1],
  "neighbors": {
    "north": "room_bell_tower",
    "east": "room_crypt_stairs",
    "south": "room_courtyard"
  },
  "locks": [
    {
      "direction": "east",
      "lock_id": "lock_crypt_iron_gate",
      "requires": "item_rusted_key"
    }
  ]
}
```

Wave Function Collapse can be used for room layout and biome adjacency, but quest progression should be graph-constrained first.

## 17. Puzzle System

Puzzles should be first-class entities, not improvised text.

Puzzle types:

* lock/key
* missing component
* symbolic sequence
* code/password
* dialogue deduction
* evidence board
* machine repair
* ritual assembly
* environmental transformation
* hidden object
* inventory combination

Each puzzle must declare:

* required objects
* required clues
* required locations
* solution condition
* hints
* failure states
* narrative purpose

Example:

```json
{
  "puzzle_id": "puzzle_chapel_bell",
  "type": "machine_repair",
  "description": "The chapel bell cannot ring because its clapper is missing.",
  "required_items": ["item_bell_clapper", "item_rusted_chain"],
  "required_clues": ["clue_childs_drawing"],
  "solution_action": {
    "action": "repair",
    "target": "object_chapel_bell"
  },
  "effects_on_solve": [
    {
      "type": "unlock_room",
      "room_id": "room_crypt"
    }
  ],
  "hints": [
    "A drawing shows a child hiding something heavy beneath the stairs.",
    "The bell moves, but makes no sound."
  ]
}
```

## 18. Dialogue System

NPC dialogue should be constrained by:

* what the NPC knows
* what the player knows
* what the NPC wants
* emotional state
* relationship score
* secrets
* current quest state

Dialogue should not be fully freeform in the MVP.

Use a hybrid system:

* generated dialogue nodes
* player choices
* optional freeform question input later

NPCs should not reveal information they do not know. The dialogue generator must retrieve the NPC knowledge graph before responding.

## 19. Art and ComfyUI Integration

ComfyUI should be treated as an asset-generation backend.

The game should send:

* workflow template ID
* prompt
* negative prompt
* seed
* room/object/NPC metadata
* reference image IDs if available
* character consistency data
* style palette
* output path

The backend should receive:

* generated image path
* generation metadata
* seed
* workflow hash
* prompt hash
* optional masks
* error logs

All generated assets should be cached.

Important asset types:

* room backgrounds
* object icons
* inventory icons
* NPC portraits
* enemy portraits
* UI panels
* maps
* loading screens

Character consistency should be managed through:

* fixed character descriptions
* reference images
* consistent seeds where useful
* LoRA/IP-adapter/control workflows later
* metadata storage per character

For the MVP, do not require perfect consistency. Require visual coherence.

## 20. UI Design

The base UI should be fixed and reliable.

The AI may skin:

* panel textures
* border ornaments
* button backgrounds
* inventory frame
* map parchment/screen style
* dialogue box appearance

But the AI should not redesign the whole interface layout per game.

Recommended UI:

* main scene image
* clickable hotspots
* bottom text log
* inventory bar
* character/status panel
* map button
* quest/journal button
* dialogue panel
* debug inspector toggle

The UI skin can change according to setting:

* gothic parchment
* cyberpunk terminal
* alien biomechanical panel
* occult manuscript
* decayed military interface

But layout and interaction grammar should remain stable.

## 21. Experience, Crafting, and Talents

These systems can be dynamic later, but should not be part of the first prototype.

Suggested development order:

1. inventory
2. item use
3. puzzle flags
4. basic player stats
5. skill checks
6. simple crafting
7. talents/perks
8. setting-specific progression systems

Crafting should be recipe-based, not invented on every action.

Example:

```json
{
  "recipe_id": "recipe_repair_radio",
  "inputs": ["item_broken_radio", "item_small_battery", "item_copper_wire"],
  "output": "item_working_radio",
  "required_skill": {
    "skill": "tinkering",
    "dc": 12
  }
}
```

## 22. RAG and Style Transfer Warning

The project may use books, comics, modules, and other references for inspiration during personal research. However, if the game is released, the pipeline should avoid direct imitation of copyrighted authors, living artists, franchises, or protected visual styles.

Recommended safe approach:

* use public-domain texts
* use original setting bibles
* describe style abstractly
* avoid naming living artists in generation prompts
* store provenance of reference material
* add a “release safety mode” that filters risky references

The project can still be aesthetically rich without cloning specific IP.

## 23. Suggested Repository Structure

```text
labyrinth-engine/
  README.md
  docs/
    PROJECT_DOSSIER.md
    ARCHITECTURE.md
    MVP_SCOPE.md
    DATA_SCHEMAS.md
    AI_PIPELINE.md
    GAME_DESIGN_NOTES.md
  backend/
    app/
      main.py
      config.py
      api/
      core/
        state_engine.py
        event_log.py
        validators.py
        rule_engine.py
      generation/
        world_architect.py
        quest_designer.py
        map_designer.py
        room_director.py
        npc_writer.py
        puzzle_designer.py
        visual_director.py
        continuity_critic.py
      models/
        schemas.py
        game_state.py
        world_contract.py
      storage/
        sqlite_store.py
        vector_store.py
        graph_store.py
      llm/
        client.py
        prompts.py
        json_repair.py
      comfy/
        client.py
        workflows/
      tests/
    pyproject.toml
  client-godot/
    project.godot
    scenes/
    scripts/
    assets/
  shared/
    schemas/
    examples/
      gothic_manor_world.json
      cyberpunk_hotel_world.json
  tools/
    generate_world.py
    validate_world.py
    export_to_godot.py
```

## 24. Backend API Sketch

### Create new game

```http
POST /games
```

Request:

```json
{
  "seed": 123456,
  "genre": "gothic_survival_horror",
  "room_count": 8,
  "difficulty": "normal",
  "visual_style": "decayed_chapel_occult"
}
```

Response:

```json
{
  "game_id": "game_001",
  "current_room": {},
  "player_state": {},
  "available_actions": []
}
```

### Get current state

```http
GET /games/{game_id}/state
```

### Submit player action

```http
POST /games/{game_id}/actions
```

Request:

```json
{
  "actor_id": "player",
  "action_type": "use_item_on",
  "item_id": "item_rusted_key",
  "target_id": "object_oak_desk"
}
```

Response:

```json
{
  "success": true,
  "events": [],
  "narration": "The rusted key resists, then turns with a wet metallic click.",
  "updated_room": {},
  "updated_inventory": []
}
```

### Generate asset

```http
POST /assets/generate
```

### Validate world

```http
POST /worlds/{world_id}/validate
```

## 25. Testing Requirements

The project must include automated tests from the beginning.

Minimum tests:

* generated JSON validates against schemas
* all rooms are reachable
* all required quest items are reachable
* every lock has a key or alternate solution
* every ending has a possible event path
* every NPC reference points to an existing NPC
* every item reference points to an existing item
* every puzzle has a solution
* player cannot acquire non-portable objects
* dead NPCs cannot speak unless world rules allow ghosts
* LLM narration cannot mutate state directly

Add property-based tests later for randomly generated worlds.

## 26. Debug Tools

The prototype needs a debug inspector.

Debug inspector should show:

* current room ID
* visible entities
* hidden entities
* inventory
* active quests
* solved puzzles
* known clues
* event log
* NPC states
* reachable rooms
* validation warnings
* raw LLM outputs
* rejected AI proposals

Without this, debugging generative gameplay will become impossible.

## 27. MVP Development Milestones

### Milestone 1: Deterministic Text Prototype

No Godot, no images.

Build:

* backend
* schemas
* room graph
* inventory
* event log
* action resolution
* simple generated world
* CLI interface

Goal:
The player can move, inspect, pick up items, use items, solve one puzzle, and finish the game.

### Milestone 2: AI World Generation

Add:

* LLM world generation
* strict JSON schemas
* validators
* retry/repair loop
* generated NPCs
* generated rooms
* generated quest graph

Goal:
A new valid mini-adventure is generated from a seed.

### Milestone 3: Godot Client

Add:

* room view
* text panel
* inventory
* clickable entity list
* backend connection
* save/load

Goal:
The generated adventure is playable in a basic UI.

### Milestone 4: Generated Images

Add:

* ComfyUI integration
* room background generation
* NPC portraits
* object icons
* cached assets

Goal:
The adventure has generated visual identity.

### Milestone 5: Hotspots and Segmentation

Add:

* clickable regions
* SAM/SAM2 or manual/editor-assisted hotspot generation
* entity-to-region matching

Goal:
The player can click objects directly in the scene image.

### Milestone 6: Dialogue and Skill Checks

Add:

* constrained NPC dialogue
* player stats
* deterministic dice checks
* LLM narration

Goal:
The game begins to feel like an RPG rather than a static puzzle.

### Milestone 7: Combat or Threat System

Add:

* simple enemy logic
* stress/health
* danger events
* deterministic action resolution
* AI narration

Goal:
The game has risk, failure, and tactical choice.

## 28. Recommended First Implementation

Start with a Python-only text prototype.

The first target should be:

```text
python tools/generate_world.py --genre gothic_horror --rooms 8 --seed 123
python tools/validate_world.py generated/world_123.json
python tools/play_cli.py generated/world_123.json
```

The CLI should support:

```text
look
go north
inspect desk
open desk
take key
inventory
use key on chapel door
talk to elias
solve bell puzzle
```

This will prove the real core before any art or UI work.

## 29. Codex Initial Task Prompt

Use this prompt to start implementation:

```text
You are helping implement Labyrinth Engine, a generative dungeon crawler / point-and-click RPG.

Do not start with graphics. First build the deterministic Python backend and CLI prototype.

Create a clean Python project under backend/ with Pydantic models for GameSession, WorldContract, Room, Entity, Item, NPC, QuestGoal, Puzzle, InteractionRule, Event, and PlayerState.

Implement:
1. A simple SQLite or JSON-file persistence layer.
2. An event-sourced state engine.
3. A deterministic rule engine for movement, inspection, taking items, opening containers, using items on targets, and solving puzzles.
4. A static example world called gothic_manor_world.json with 6 rooms, at least 8 items/entities, 2 NPCs, 1 main quest, 2 puzzles, and 1 ending.
5. A world validator that checks reachability, missing references, impossible locks, and unsatisfied quest dependencies.
6. A CLI runner that lets the player move, inspect, take items, use items, talk, view inventory, and finish the adventure.
7. Unit tests for all core mechanics.

Important architectural rule:
LLM/generative functionality must not directly mutate game state. All state changes must be represented as validated events.

Do not implement ComfyUI, SAM, Godot, or LLM calls yet. Leave interfaces/stubs for future modules, but focus on a working deterministic core.

Use clear module boundaries:
- core/state_engine.py
- core/rule_engine.py
- core/event_log.py
- core/validators.py
- models/schemas.py
- storage/json_store.py
- cli/play_cli.py
- examples/gothic_manor_world.json
- tests/

After implementation, provide a concise summary of how to run the CLI and tests.
```

## 30. Non-Goals for the First Version

Do not implement these yet:

* infinite map generation
* fully freeform object schemas
* freeform combat
* real-time image generation during every click
* multiplayer
* full open world
* AI-generated UI layout
* voice acting
* crafting trees
* large RAG ingestion
* graph database infrastructure
* cloud deployment

These are attractive, but premature.

## 31. Key Risks

### Risk 1: Incoherent AI world

Mitigation:

* world contract
* schemas
* validators
* graph checks
* event sourcing

### Risk 2: Unsolvable generated puzzles

Mitigation:

* explicit puzzle dependency graph
* automatic reachability tests
* required solution path
* validator before play

### Risk 3: Too much latency

Mitigation:

* generate adventure before gameplay
* cache all assets
* use deterministic actions where possible
* use local models for small tasks

### Risk 4: AI mutates state inconsistently

Mitigation:

* LLM never writes directly to game state
* LLM outputs proposals
* rule engine commits events

### Risk 5: Visual objects do not match game objects

Mitigation:

* metadata-first generation
* asset manifest
* segmentation as assistant only
* debug hotspot editor

### Risk 6: Scope explosion

Mitigation:

* CLI first
* one small adventure
* no combat until core is fun
* no infinite generation until fixed generation works

## 32. Final Project Philosophy

This project should not try to prove that AI can replace game design.

It should prove something more interesting:

A generative AI system can become a procedural author inside a strict game architecture, producing strange, replayable, coherent adventures while deterministic systems preserve fairness, continuity, and playability.

The long-term vision is a community-first research game where generated adventures are inspectable, shareable, modifiable, and replayable. Each game should feel like discovering a cursed module written by an alien dungeon master, but underneath it must be engineered with the discipline of a real RPG engine.
