from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from backend.generation.artifacts import GenerationArtifactStore
from backend.generation.local_model import LocalModelAdapter
from backend.generation.ollama import OllamaAdapter
from backend.generation.pipeline import WorldGenerationPipeline
from backend.generation.prompts import build_world_prompt
from backend.generation.proposals import WorldModelAdapter
from backend.models.generation import GenerationRequest, RawModelOutput


class RawFileAdapter:
    model_name = "raw_file"

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def generate_world(self, request: GenerationRequest) -> RawModelOutput:
        return RawModelOutput(
            model_name=self.model_name,
            prompt=request.prompt,
            text=self.path.read_text(encoding="utf-8"),
            parameters={"source_path": str(self.path)},
            seed=request.seed,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate and validate an offline world proposal.")
    parser.add_argument("--request-id", default="world_000001", help="Stable request id for artifact naming.")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--genre", default="gothic_survival_horror")
    parser.add_argument("--room-count", type=int, default=6)
    parser.add_argument("--tone", action="append", default=[])
    parser.add_argument("--output-root", default="generated")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--raw-output-file", help="Read model output from a local text/JSON file.")
    source.add_argument("--local-command", help="Local model command that reads prompt stdin and writes JSON stdout.")
    source.add_argument("--ollama-model", help="Local Ollama model name to call through /api/chat JSON mode.")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama base URL.")
    args = parser.parse_args(argv)

    request = GenerationRequest(
        request_id=args.request_id,
        seed=args.seed,
        genre=args.genre,
        room_count=args.room_count,
        tone=args.tone,
    )
    request = request.model_copy(update={"prompt": build_world_prompt(request)})
    adapter: WorldModelAdapter
    if args.raw_output_file:
        raw_output_path = Path(args.raw_output_file)
        if not raw_output_path.exists():
            print(
                f"Raw output file not found: {raw_output_path}\n"
                "Create this file by saving model JSON first. For staged generation, "
                "save the final assembly stage output as a bare WorldContract JSON object, "
                "then pass that file with --raw-output-file.",
                file=sys.stderr,
            )
            return 2
        adapter = RawFileAdapter(raw_output_path)
    elif args.local_command:
        adapter = LocalModelAdapter(shlex.split(args.local_command), model_name="local_command")
    else:
        adapter = OllamaAdapter(args.ollama_model, base_url=args.ollama_url)

    pipeline = WorldGenerationPipeline(adapter, GenerationArtifactStore(args.output_root))
    attempt = pipeline.run(request)
    print(f"Generation attempt: {attempt.status.upper()}")
    print(f"Artifacts: {attempt.artifact_dir}")
    if attempt.accepted_world_path:
        print(f"Accepted world: {attempt.accepted_world_path}")
    if attempt.rejected_reason:
        print(f"Rejected reason: {attempt.rejected_reason}")
    if attempt.validation.errors:
        print("Errors:")
        for error in attempt.validation.errors:
            print(f"- {error}")
    return 0 if attempt.accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
