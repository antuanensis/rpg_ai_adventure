# Current Project Documentation Structure

This file reflects the documentation layout that future humans and agents
should use now. Earlier numbered folders are preserved as project history, but
new work should start from the canonical unnumbered folders unless a task says
otherwise.

```text
docs/
  README.md

  project/
    vision.md
    principles.md
    glossary.md
    roadmap.md
    non_goals.md
    risks.md

  architecture/
    overview.md
    data_model.md
    persistence.md

  specs/
    README.md
    spec_template.md

  adr/
    README.md
    adr_template.md

  devlog/
    README.md
    2026-06.md

  tasks/
    README.md
    active.md
    backlog.md
    done.md
    codex_task_template.md

  testing/
    README.md
    test_strategy.md
    regression_plan.md

  prompts/
    README.md
    world_generation_fixture.md

  research/
    README.md

  release/
    README.md

  00_project/
    initial_prompt.md
    project_vision.md

  03_specs/
    mvp_cli_adventure.md
    offline_world_generation.md

  04_adr/
    0001-json-file-persistence-for-cli-mvp.md
    0002-offline-world-generation-proposals.md

  05_devlog/
    2026-06.md

  09_examples/
    gothic_manor/
      walkthrough.md
      validation_report.md
```

## Canonical Folders

### `project/`

Stable project identity: vision, principles, glossary, roadmap, risks, and
explicit non-goals.

### `architecture/`

Current technical overview, core data model notes, and persistence decisions.
Add new architecture notes here when they describe how the system is shaped.

### `specs/`

The front door for new implementation-ready specs. Existing detailed specs
currently live in `03_specs/`; use `spec_template.md` when writing a new one.

### `adr/`

The front door for new Architecture Decision Records. Accepted historical ADRs
currently live in `04_adr/`; use `adr_template.md` for new decisions.

### `devlog/`

Current chronological development history. Update the current monthly file
after meaningful implementation or documentation repair sessions.

### `tasks/`

Project task tracking. Start future development by reading:

- `tasks/active.md`
- `tasks/backlog.md`
- `tasks/done.md`
- `tasks/codex_task_template.md`

The current active task is intentionally small: add a generated-world attempt
review command without letting generation artifacts mutate gameplay state.

### `testing/`

Test strategy and regression plan for the deterministic engine, CLI tools,
example world, and generation proposal boundary.

### `prompts/`

Durable prompt fixtures and stdin/stdout wrapper contracts for offline model
experiments.

### `research/`

Research notes and source material. Keep exploratory material here instead of
mixing it with specs or architecture decisions.

### `release/`

Placeholder for future packaging, licensing, IP safety, and release checklist
work. Do not expand this area until release work is active.

## Historical Numbered Folders

The numbered folders remain useful project history and detailed source
material:

- `00_project/` contains the original project prompt and early vision.
- `03_specs/` contains implemented detailed specs for the CLI MVP and offline
  world generation.
- `04_adr/` contains accepted ADRs from the first backend milestone.
- `05_devlog/` contains the original June 2026 development log.
- `09_examples/` contains gothic manor walkthrough and validation notes.

Do not create new numbered folders by default. Prefer the canonical folders
above unless a migration task explicitly calls for old material to be moved.

## Optional Future Folders

These may become useful later, but should not be created until a documented
task needs them:

- `design/` for game design, player experience, UI/UX, art, and audio notes
- `evals/` for generation and gameplay regression evaluations
- `traces/` for preserved model or agent run traces
- `model_cards/` for local or hosted model notes
- `datasets/` for documented non-secret data inputs
- `safety/` for AI, content, and IP safety policies
- `retrospectives/` for milestone reviews

Keeping future folders optional helps the repo avoid empty structure drift while
the deterministic backend and CLI prototype are still the priority.
