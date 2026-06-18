from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.generation.repair_prompts import WorldRepairPromptError, build_world_repair_prompt
from backend.models.generation import GenerationAttempt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a focused repair prompt from a rejected world-generation attempt.")
    parser.add_argument("--attempt-dir", required=True, help="Path to a generation attempt directory containing attempt.json.")
    parser.add_argument("--output", required=True, help="Path for the repair prompt text file.")
    args = parser.parse_args(argv)

    try:
        attempt = _load_attempt(Path(args.attempt_dir))
        prompt = build_world_repair_prompt(attempt)
    except (OSError, json.JSONDecodeError, ValidationError, WorldRepairPromptError) as exc:
        print(f"Repair prompt failed: {exc}", file=sys.stderr)
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(prompt, encoding="utf-8")
    print(f"Repair prompt: {output_path}")
    return 0


def _load_attempt(attempt_dir: Path) -> GenerationAttempt:
    attempt_path = attempt_dir / "attempt.json"
    data = json.loads(attempt_path.read_text(encoding="utf-8"))
    return GenerationAttempt.model_validate(data)


if __name__ == "__main__":
    raise SystemExit(main())
