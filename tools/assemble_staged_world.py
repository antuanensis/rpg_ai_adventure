from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.generation.staged_assembly import (
    StagedAssemblyError,
    assemble_staged_world_from_files,
    default_stage_path,
)
from backend.models.generation import WorldGenerationStage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble staged world-generation JSON into one raw WorldContract proposal.")
    parser.add_argument("--stage-dir", help="Directory containing 01_world_brief.json through 05_rules_and_endings.json.")
    parser.add_argument("--world-brief", help="Path to accepted world_brief JSON.")
    parser.add_argument("--map", dest="room_map", help="Path to accepted map JSON.")
    parser.add_argument("--cast-and-objects", help="Path to accepted cast_and_objects JSON.")
    parser.add_argument("--puzzles-and-quests", help="Path to accepted puzzles_and_quests JSON.")
    parser.add_argument("--rules-and-endings", help="Path to accepted rules_and_endings JSON.")
    parser.add_argument("--output", required=True, help="Path for the assembled raw WorldContract JSON proposal.")
    args = parser.parse_args(argv)

    try:
        assembled = assemble_staged_world_from_files(
            world_brief_path=_stage_path(args, "world_brief", "world_brief"),
            map_path=_stage_path(args, "map", "room_map"),
            cast_and_objects_path=_stage_path(args, "cast_and_objects", "cast_and_objects"),
            puzzles_and_quests_path=_stage_path(args, "puzzles_and_quests", "puzzles_and_quests"),
            rules_and_endings_path=_stage_path(args, "rules_and_endings", "rules_and_endings"),
        )
    except StagedAssemblyError as exc:
        print(f"Assembly failed: {exc}", file=sys.stderr)
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(assembled, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Assembled WorldContract proposal: {output_path}")
    print(f"Validate with: .venv/bin/python tools/generate_world.py --raw-output-file {output_path}")
    return 0


def _stage_path(args: argparse.Namespace, stage: WorldGenerationStage, arg_name: str) -> Path:
    explicit_path = getattr(args, arg_name)
    if explicit_path:
        return Path(explicit_path)
    if args.stage_dir:
        return default_stage_path(Path(args.stage_dir), stage)
    raise StagedAssemblyError(f"provide --{arg_name.replace('_', '-')} or --stage-dir")


if __name__ == "__main__":
    raise SystemExit(main())
