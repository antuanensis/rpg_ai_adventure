from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def call_ollama_json(
    *,
    model: str,
    prompt: str,
    base_url: str,
    options: dict[str, Any],
    timeout_seconds: int,
) -> str:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "format": "json",
        "options": options,
    }
    api_request = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(api_request, timeout=timeout_seconds) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        detail = f": {body}" if body else ""
        raise RuntimeError(f"Ollama request failed with HTTP {exc.code}{detail}") from exc

    content = data.get("message", {}).get("content")
    if not isinstance(content, str):
        raise ValueError("Ollama response did not include message.content")
    return content


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one prompt through Ollama JSON mode.")
    parser.add_argument("--model", default="llama3:latest")
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args(argv)

    prompt_path = Path(args.prompt_file)
    if not prompt_path.exists():
        print(f"Prompt file not found: {prompt_path}", file=sys.stderr)
        return 2

    options: dict[str, Any] = {"temperature": args.temperature}
    if args.seed is not None:
        options["seed"] = args.seed

    try:
        content = call_ollama_json(
            model=args.model,
            prompt=prompt_path.read_text(encoding="utf-8"),
            base_url=args.ollama_url,
            options=options,
            timeout_seconds=args.timeout,
        )
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        print(f"Ollama returned non-JSON content: {exc.msg} at line {exc.lineno} column {exc.colno}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(parsed, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote JSON: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
