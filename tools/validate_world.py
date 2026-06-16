from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.core.validators import ValidationReport, validate_world
from backend.storage.json_store import JsonStore


DEFAULT_WORLD_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_world.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a Labyrinth Engine world contract.")
    parser.add_argument("world", nargs="?", default=str(DEFAULT_WORLD_PATH), help="Path to a world JSON file.")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable validation report.")
    args = parser.parse_args(argv)

    world = JsonStore().load_world(args.world)
    report = validate_world(world)
    if args.json:
        print(json.dumps(report_to_dict(report), indent=2, sort_keys=True))
    else:
        print(format_report(report))
    return 0 if report.is_valid else 1


def report_to_dict(report: ValidationReport) -> dict:
    return {
        "is_valid": report.is_valid,
        "errors": report.errors,
        "warnings": report.warnings,
        "reachable_rooms": sorted(report.reachable_rooms),
        "reachable_event_specs": sorted(report.reachable_event_specs),
    }


def format_report(report: ValidationReport) -> str:
    lines = ["World validation: PASS" if report.is_valid else "World validation: FAIL"]
    if report.errors:
        lines.append("")
        lines.append("Errors:")
        lines.extend(f"- {error}" for error in report.errors)
    if report.warnings:
        lines.append("")
        lines.append("Warnings:")
        lines.extend(f"- {warning}" for warning in report.warnings)
    lines.append("")
    lines.append("Reachable rooms:")
    if report.reachable_rooms:
        lines.extend(f"- {room_id}" for room_id in sorted(report.reachable_rooms))
    else:
        lines.append("- none")
    lines.append("")
    lines.append("Reachable event specs:")
    if report.reachable_event_specs:
        lines.extend(f"- {spec}" for spec in sorted(report.reachable_event_specs))
    else:
        lines.append("- none")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
