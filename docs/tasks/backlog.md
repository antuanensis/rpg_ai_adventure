# Backlog

## Near-Term

- [ ] Add another deterministic example world or a smaller invalid-world fixture
  set for validator regression tests.
- [ ] Add compact schema/example prompt guidance or a proposal-repair pass for
  local Ollama world generation.
- [ ] Add SQLite-backed provenance for prompts, model outputs, proposal status,
  accepted narrative records, and event links before runtime generation.
- [ ] Build acceptance tooling for `WorldPatchProposal` records.
- [ ] Implement visual proposal artifact models and validation from
  `docs/specs/visual_proposal_contract.md`.

## Later

- [ ] Evaluate SQLite once generated worlds or save files need indexing.
- [ ] Add a thin FastAPI boundary for client experiments.
- [ ] Build a Godot client as presentation only.
- [ ] Add deterministic combat or threat mechanics with tests.
- [ ] Add runtime AI narration after mechanical resolution is known.

## Ideas / Parking Lot

- [ ] Retry local generation with `qwen2.5-coder:latest` if Llama3 continues to
  miss the contract.
- [ ] World quality scoring for generated proposal review.
- [ ] Scenario packs for different public-domain genres.
- [ ] Structured prompt registry and model-card notes.
- [ ] Evaluate Instructor or PydanticAI once retries, provider portability,
  observability, evals, or richer agent workflows become necessary.
- [ ] Release-mode IP safety checks for generated content.

## Explicit Non-Goals For Now

- [ ] Runtime freeform LLM action authority.
- [ ] Real-time image generation during play.
- [ ] Image or hotspot models creating authoritative gameplay IDs.
- [ ] Multiplayer.
- [ ] Cloud deployment.
- [ ] Large-scale RAG or graph database integration.
