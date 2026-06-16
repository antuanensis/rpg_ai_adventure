# Roadmap

## Now

- Maintain the deterministic CLI prototype.
- Keep the gothic manor world validating and playable.
- Use generated-attempt review tooling and quality warnings to prepare the first
  real offline LLM trial.
- Keep LLM output layered: initial worlds, runtime patch proposals, narrative
  and dialogue proposals, prompt plans, and later visual proposals.
- Keep image generation as offline visual proposal work, not runtime authority.

## Next

- Expand example-world coverage and regression playthroughs.
- Improve local Ollama JSON-mode contract following after the first
  `llama3:latest` attempt produced non-contract JSON.
- Add SQLite-backed provenance before runtime narrative or dialogue generation.
- Consider SQLite only when querying or scale requires it.

## Later

- Add a thin API boundary for clients.
- Build a Godot presentation client.
- Add runtime AI narration only after deterministic resolution.
- Explore image generation, segmentation, RAG, and graph tooling as optional
  proposal or presentation layers.
