from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.generation.prompts import build_world_prompt_pack
from backend.models.generation import GenerationRequest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create staged prompts for offline world generation.")
    parser.add_argument("--request-id", default="request_staged_world_001", help="Stable request id for the prompt pack.")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--genre", default="gothic_survival_horror")
    parser.add_argument("--room-count", type=int, default=6)
    parser.add_argument("--tone", action="append", default=[])
    parser.add_argument("--output", help="Optional path for the prompt pack JSON.")
    parser.add_argument("--prompt-dir", help="Optional directory for one prompt text file per stage.")
    args = parser.parse_args(argv)

    request = GenerationRequest(
        request_id=args.request_id,
        seed=args.seed,
        genre=args.genre,
        room_count=args.room_count,
        tone=args.tone,
    )
    prompt_pack = build_world_prompt_pack(request)
    prompt_pack_json = json.dumps(prompt_pack.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(prompt_pack_json, encoding="utf-8")
        print(f"Prompt pack: {output_path}")
    else:
        print(prompt_pack_json, end="")

    if args.prompt_dir:
        prompt_dir = Path(args.prompt_dir)
        prompt_dir.mkdir(parents=True, exist_ok=True)
        for index, stage_prompt in enumerate(prompt_pack.prompts, start=1):
            prompt_path = prompt_dir / f"{index:02d}_{stage_prompt.stage}.txt"
            prompt_path.write_text(stage_prompt.prompt, encoding="utf-8")
        print(f"Stage prompts: {prompt_dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
