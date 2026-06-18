from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.generation.contract_validators import ProposalValidationReport, validate_world_patch_proposal
from backend.models.generation import WorldPatchProposal
from backend.models.schemas import Event
from backend.storage.json_store import JsonStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate and review a WorldPatchProposal JSON record.")
    parser.add_argument("world", help="Accepted WorldContract JSON file.")
    parser.add_argument("proposal", help="WorldPatchProposal JSON file to review.")
    parser.add_argument("--events-file", help="Optional JSON file containing prior Event records or a save object.")
    parser.add_argument("--output", help="Optional path for a JSON acceptance report.")
    args = parser.parse_args(argv)

    try:
        world = JsonStore().load_world(args.world)
        proposal = _load_patch_proposal(Path(args.proposal))
        events = _load_events(Path(args.events_file)) if args.events_file else []
    except (OSError, json.JSONDecodeError, ValidationError, KeyError, TypeError, ValueError) as exc:
        print(f"WorldPatchProposal review failed: {exc}", file=sys.stderr)
        return 2

    report = validate_world_patch_proposal(world, events, proposal)
    status = "accepted" if report.is_valid else "rejected"
    output_data = _report_data(proposal, report, status)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(output_data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"WorldPatchProposal: {status.upper()}")
    print(f"proposal_id: {proposal.proposal_id}")
    if args.output:
        print(f"report: {args.output}")
    for error in report.errors:
        print(f"- {error}")
    for warning in report.warnings:
        print(f"- warning: {warning}")
    return 0 if report.is_valid else 1


def _load_patch_proposal(path: Path) -> WorldPatchProposal:
    data = json.loads(path.read_text(encoding="utf-8"))
    return WorldPatchProposal.model_validate(data)


def _load_events(path: Path) -> list[Event]:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_events = data["events"] if isinstance(data, dict) and "events" in data else data
    if not isinstance(raw_events, list):
        raise ValueError("events file must contain a JSON list or an object with an events list")
    return [Event.model_validate(raw_event) for raw_event in raw_events]


def _report_data(
    proposal: WorldPatchProposal,
    report: ProposalValidationReport,
    status: str,
) -> dict[str, Any]:
    return {
        "proposal_id": proposal.proposal_id,
        "world_id": proposal.world_id,
        "status": status,
        "accepted": report.is_valid,
        "errors": report.errors,
        "warnings": report.warnings,
    }


if __name__ == "__main__":
    raise SystemExit(main())
