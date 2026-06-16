from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

from backend.storage.json_store import JsonStore
from tools.generate_world import main as generate_main
from tools.plan_world_generation import main as plan_generation_main
from tools.playthrough_world import main as playthrough_main
from tools.run_ollama_prompt import main as run_ollama_prompt_main
from tools.validate_world import main as validate_main


WORLD_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_world.json"
SCRIPT_PATH = Path(__file__).resolve().parents[1] / "backend" / "examples" / "gothic_manor_playthrough.json"
WRAPPER_PATH = Path(__file__).resolve().parents[1] / "tools" / "local_model_echo_world.py"


class FakeOllamaResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self) -> "FakeOllamaResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


def test_validate_world_tool_reports_success(capsys):
    exit_code = validate_main([str(WORLD_PATH)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "World validation: PASS" in output
    assert "room_crypt" in output
    assert "ENDING_TRIGGERED:ending_seal_manor" in output


def test_validate_world_tool_reports_failure(tmp_path, capsys, world):
    data = world.model_dump(mode="json")
    data["rooms"][0]["exits"][0]["target_room_id"] = "room_nowhere"
    broken_path = tmp_path / "broken_world.json"
    broken_path.write_text(json.dumps(data), encoding="utf-8")

    exit_code = validate_main([str(broken_path)])

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "World validation: FAIL" in output
    assert "room_nowhere" in output


def test_playthrough_world_tool_runs_gothic_manor(capsys):
    exit_code = playthrough_main([str(WORLD_PATH), "--script", str(SCRIPT_PATH)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Playthrough: PASS" in output
    assert "Final status: completed" in output


def test_generate_world_tool_accepts_example_local_command_wrapper(tmp_path, capsys):
    exit_code = generate_main(
        [
            "--request-id",
            "request_wrapper",
            "--seed",
            "123",
            "--output-root",
            str(tmp_path),
            "--local-command",
            f"{sys.executable} {WRAPPER_PATH}",
        ]
    )

    output = capsys.readouterr().out
    artifact_dir = tmp_path / "attempt_request_wrapper"
    assert exit_code == 0
    assert "Generation attempt: ACCEPTED" in output
    assert (artifact_dir / "accepted_world.json").exists()
    assert not (artifact_dir / "save.json").exists()


def test_generate_world_tool_reports_missing_raw_output_file(tmp_path, capsys):
    missing_path = tmp_path / "missing_world.json"

    exit_code = generate_main(
        [
            "--request-id",
            "request_missing_raw_file",
            "--seed",
            "123",
            "--raw-output-file",
            str(missing_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Raw output file not found" in captured.err
    assert str(missing_path) in captured.err
    assert "final assembly stage output" in captured.err


def test_plan_world_generation_tool_writes_prompt_pack_and_stage_files(tmp_path, capsys):
    output_path = tmp_path / "prompt_pack.json"
    prompt_dir = tmp_path / "stage_prompts"

    exit_code = plan_generation_main(
        [
            "--request-id",
            "request_staged_world",
            "--seed",
            "123",
            "--tone",
            "gothic",
            "--tone",
            "inspectable",
            "--room-count",
            "6",
            "--output",
            str(output_path),
            "--prompt-dir",
            str(prompt_dir),
        ]
    )

    output = capsys.readouterr().out
    prompt_pack = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert "Prompt pack:" in output
    assert "Stage prompts:" in output
    assert prompt_pack["request_id"] == "request_staged_world"
    assert [prompt["stage"] for prompt in prompt_pack["prompts"]] == [
        "world_brief",
        "map",
        "cast_and_objects",
        "puzzles_and_quests",
        "rules_and_endings",
        "assembly",
    ]
    assert (prompt_dir / "01_world_brief.txt").exists()
    assert (prompt_dir / "06_assembly.txt").exists()


def test_run_ollama_prompt_tool_requests_json_mode_and_writes_clean_json(tmp_path, capsys, monkeypatch):
    captured = {}
    prompt_path = tmp_path / "prompt.txt"
    output_path = tmp_path / "stage.json"
    prompt_path.write_text("Return JSON.", encoding="utf-8")

    def fake_urlopen(request, timeout):
        captured["timeout"] = timeout
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeOllamaResponse({"message": {"content": '{"b": 2, "a": 1}'}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    exit_code = run_ollama_prompt_main(
        [
            "--model",
            "llama3:latest",
            "--prompt-file",
            str(prompt_path),
            "--output",
            str(output_path),
            "--seed",
            "123",
            "--timeout",
            "3",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Wrote JSON:" in output
    assert captured["timeout"] == 3
    assert captured["payload"]["format"] == "json"
    assert captured["payload"]["options"] == {"temperature": 0.0, "seed": 123}
    assert json.loads(output_path.read_text(encoding="utf-8")) == {"a": 1, "b": 2}


def test_run_ollama_prompt_tool_rejects_non_json_model_content(tmp_path, capsys, monkeypatch):
    prompt_path = tmp_path / "prompt.txt"
    output_path = tmp_path / "stage.json"
    prompt_path.write_text("Return JSON.", encoding="utf-8")

    def fake_urlopen(request, timeout):
        return FakeOllamaResponse({"message": {"content": "Here is JSON: {}"}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    exit_code = run_ollama_prompt_main(
        [
            "--prompt-file",
            str(prompt_path),
            "--output",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Ollama returned non-JSON content" in captured.err
    assert not output_path.exists()
