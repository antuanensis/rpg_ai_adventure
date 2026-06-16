from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.models.generation import GenerationAttempt


ReviewStatus = Literal["accepted", "rejected", "malformed"]


@dataclass
class AttemptReview:
    attempt_id: str
    status: ReviewStatus
    artifact_dir: str
    model_name: str | None = None
    seed: int | None = None
    accepted_world_path: str | None = None
    rejected_reason: str | None = None
    parse_errors: list[str] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    malformed_error: str | None = None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review offline world-generation attempt artifacts.")
    parser.add_argument("root", nargs="?", default="generated", help="Artifact root containing attempt_* folders.")
    parser.add_argument(
        "--status",
        choices=["all", "accepted", "rejected", "malformed"],
        default="all",
        help="Filter attempts by review status.",
    )
    parser.add_argument("--json", action="store_true", help="Print a machine-readable review summary.")
    args = parser.parse_args(argv)

    root = Path(args.root)
    reviews = [review for review in review_attempts(root) if args.status == "all" or review.status == args.status]
    if args.json:
        print(json.dumps(review_report(root, reviews), indent=2, sort_keys=True))
    else:
        print(format_reviews(root, reviews))
    return 0


def review_attempts(root: Path) -> list[AttemptReview]:
    if not root.exists():
        return []
    return [read_attempt_review(directory) for directory in sorted(root.iterdir()) if _is_attempt_dir(directory)]


def read_attempt_review(directory: Path) -> AttemptReview:
    attempt_path = directory / "attempt.json"
    if not attempt_path.exists():
        return AttemptReview(
            attempt_id=directory.name,
            status="malformed",
            artifact_dir=str(directory),
            malformed_error="missing attempt.json",
        )
    try:
        data = json.loads(attempt_path.read_text(encoding="utf-8"))
        attempt = GenerationAttempt.model_validate(data)
    except json.JSONDecodeError as exc:
        return _malformed_review(directory, f"invalid attempt.json: {exc.msg} at line {exc.lineno} column {exc.colno}")
    except ValidationError as exc:
        return _malformed_review(directory, "attempt.json failed GenerationAttempt validation: " + _format_errors(exc))
    except OSError as exc:
        return _malformed_review(directory, f"could not read attempt.json: {exc}")

    return AttemptReview(
        attempt_id=attempt.attempt_id,
        status=attempt.status,
        artifact_dir=attempt.artifact_dir,
        model_name=attempt.raw_output.model_name,
        seed=attempt.request.seed,
        accepted_world_path=attempt.accepted_world_path,
        rejected_reason=attempt.rejected_reason,
        parse_errors=list(attempt.proposal.parse_errors),
        validation_errors=list(attempt.validation.errors),
        warnings=list(attempt.validation.warnings),
    )


def review_report(root: Path, reviews: list[AttemptReview]) -> dict[str, Any]:
    return {
        "root": str(root),
        "counts": _counts(reviews),
        "attempts": [asdict(review) for review in reviews],
    }


def format_reviews(root: Path, reviews: list[AttemptReview]) -> str:
    if not reviews:
        return f"No generation attempts found under {root}."
    counts = _counts(reviews)
    lines = [
        f"Generation attempts under {root}: {len(reviews)}",
        f"Accepted: {counts['accepted']}",
        f"Rejected: {counts['rejected']}",
        f"Malformed: {counts['malformed']}",
    ]
    for review in reviews:
        lines.append("")
        lines.append(f"{review.attempt_id}: {review.status.upper()}")
        lines.append(f"  artifacts: {review.artifact_dir}")
        if review.model_name:
            lines.append(f"  model: {review.model_name}")
        if review.seed is not None:
            lines.append(f"  seed: {review.seed}")
        if review.accepted_world_path:
            lines.append(f"  accepted_world: {review.accepted_world_path}")
        if review.rejected_reason:
            lines.append(f"  rejected_reason: {review.rejected_reason}")
        _append_list(lines, "parse_errors", review.parse_errors)
        _append_list(lines, "validation_errors", review.validation_errors)
        _append_list(lines, "warnings", review.warnings)
        if review.malformed_error:
            lines.append(f"  malformed_error: {review.malformed_error}")
    return "\n".join(lines)


def _is_attempt_dir(path: Path) -> bool:
    return path.is_dir() and path.name.startswith("attempt_")


def _malformed_review(directory: Path, message: str) -> AttemptReview:
    return AttemptReview(
        attempt_id=directory.name,
        status="malformed",
        artifact_dir=str(directory),
        malformed_error=message,
    )


def _format_errors(exc: ValidationError) -> str:
    messages: list[str] = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"])
        messages.append(f"{location}: {error['msg']}" if location else error["msg"])
    return "; ".join(messages)


def _counts(reviews: list[AttemptReview]) -> dict[str, int]:
    return {
        "accepted": sum(review.status == "accepted" for review in reviews),
        "rejected": sum(review.status == "rejected" for review in reviews),
        "malformed": sum(review.status == "malformed" for review in reviews),
    }


def _append_list(lines: list[str], label: str, values: list[str]) -> None:
    if not values:
        return
    lines.append(f"  {label}:")
    lines.extend(f"    - {value}" for value in values)


if __name__ == "__main__":
    raise SystemExit(main())
