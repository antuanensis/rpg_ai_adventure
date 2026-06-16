from __future__ import annotations

import argparse
import sys
from pathlib import Path


DEFAULT_WORLD_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_world.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Example local model wrapper that reads a prompt from stdin and writes WorldContract JSON."
    )
    parser.add_argument(
        "--world",
        default=str(DEFAULT_WORLD_PATH),
        help="WorldContract JSON file to emit as deterministic fake model output.",
    )
    args = parser.parse_args(argv)

    sys.stdin.read()
    sys.stdout.write(Path(args.world).read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
