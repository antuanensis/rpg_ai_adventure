# Risks

## AI Authority Creep

Runtime model output could accidentally bypass deterministic state rules.
Mitigation: keep model adapters outside rule logic and require proposal parsing,
validation, and deterministic event commits.

## Validation Blind Spots

A world can be schema-valid but still unfun, impossible, or incoherent.
Mitigation: add quality warnings, scripted playthroughs, and regression examples.

## Documentation Drift

Older numbered docs and newer canonical docs can diverge.
Mitigation: use canonical docs as the front door and update both only when the
older detailed docs remain authoritative for a feature.

## Scope Expansion

Godot, image generation, RAG, combat, and deployment can distract from the core.
Mitigation: keep active tasks small and park non-goals in the backlog.
