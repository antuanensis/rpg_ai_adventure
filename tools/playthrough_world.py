from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.core.playthrough import run_playthrough
from backend.core.rule_engine import RuleEngine
from backend.core.validators import validate_world
from backend.models.schemas import ActionRequest
from backend.storage.json_store import JsonStore


DEFAULT_WORLD_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_world.json"
DEFAULT_SCRIPT_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_playthrough.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a deterministic scripted world playthrough.")
    parser.add_argument("world", nargs="?", default=str(DEFAULT_WORLD_PATH), help="Path to a world JSON file.")
    parser.add_argument(
        "--script",
        default=str(DEFAULT_SCRIPT_PATH),
        help="Path to a JSON list of ActionRequest objects.",
    )
    parser.add_argument("--json", action="store_true", help="Print a machine-readable playthrough report.")
    args = parser.parse_args(argv)

    store = JsonStore()
    world = store.load_world(args.world)
    validation = validate_world(world)
    if not validation.is_valid:
        print("World validation failed before playthrough:")
        for error in validation.errors:
            print(f"- {error}")
        return 1

    script = load_script(args.script)
    result = run_playthrough(RuleEngine(world), script)
    if args.json:
        print(result.model_dump_json(indent=2))
    else:
        print(f"Playthrough: {'PASS' if result.success else 'FAIL'}")
        print(f"Steps run: {result.steps_run}")
        print(f"Final status: {result.final_status}")
        if result.failure_step is not None:
            print(f"Failure step: {result.failure_step}")
            print(f"Failure message: {result.failure_message}")
    return 0 if result.success else 1


def load_script(path: str | Path) -> list[ActionRequest]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [ActionRequest.model_validate(item) for item in data]


if __name__ == "__main__":
    raise SystemExit(main())
