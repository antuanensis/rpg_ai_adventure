from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

from backend.storage.json_store import JsonStore
from tools.assemble_staged_world import main as assemble_staged_main
from tools.generate_world import main as generate_main
from tools.plan_world_generation import main as plan_generation_main
from tools.plan_world_repair import main as plan_repair_main
from tools.playthrough_world import main as playthrough_main
from tools.run_ollama_prompt import main as run_ollama_prompt_main
from tools.review_world_patch import main as review_world_patch_main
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


def test_assemble_staged_world_tool_writes_raw_world_contract(tmp_path, capsys, world):
    world_data = world.model_dump(mode="json")
    stage_dir = tmp_path / "stage_outputs"
    output_path = tmp_path / "assembled_world.json"
    stage_dir.mkdir()
    (stage_dir / "01_world_brief.json").write_text(
        json.dumps(
            {
                "world_id": world_data["world_id"],
                "title": world_data["title"],
                "genre": world_data["genre"],
                "tone": world_data["tone"],
                "rules": world_data["rules"],
                "forbidden_content": world_data["forbidden_content"],
            }
        ),
        encoding="utf-8",
    )
    (stage_dir / "02_map.json").write_text(
        json.dumps({"starting_room_id": world_data["starting_room_id"], "rooms": world_data["rooms"]}),
        encoding="utf-8",
    )
    (stage_dir / "03_cast_and_objects.json").write_text(
        json.dumps({"entities": world_data["entities"], "items": world_data["items"], "npcs": world_data["npcs"]}),
        encoding="utf-8",
    )
    (stage_dir / "04_puzzles_and_quests.json").write_text(
        json.dumps({"puzzles": world_data["puzzles"], "quests": world_data["quests"]}),
        encoding="utf-8",
    )
    (stage_dir / "05_rules_and_endings.json").write_text(
        json.dumps({"interaction_rules": world_data["interaction_rules"], "endings": world_data["endings"]}),
        encoding="utf-8",
    )

    exit_code = assemble_staged_main(["--stage-dir", str(stage_dir), "--output", str(output_path)])

    output = capsys.readouterr().out
    assembled = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert "Assembled WorldContract proposal:" in output
    assert "tools/generate_world.py --raw-output-file" in output
    assert assembled["world_id"] == world.world_id
    assert assembled["rooms"] == world_data["rooms"]
    assert "events" not in assembled


def test_plan_world_repair_tool_writes_repair_prompt(tmp_path, capsys, world):
    data = world.model_dump(mode="json")
    data["quests"][0]["required_events"].append("ITEM_ACQUIRED:item_missing_relic")
    raw_path = tmp_path / "raw_world.json"
    output_path = tmp_path / "repair_prompt.txt"
    raw_path.write_text(json.dumps(data), encoding="utf-8")
    generate_exit_code = generate_main(
        [
            "--request-id",
            "request_needs_repair",
            "--seed",
            "123",
            "--output-root",
            str(tmp_path),
            "--raw-output-file",
            str(raw_path),
        ]
    )
    assert generate_exit_code == 1

    exit_code = plan_repair_main(
        [
            "--attempt-dir",
            str(tmp_path / "attempt_request_needs_repair"),
            "--output",
            str(output_path),
        ]
    )

    output = capsys.readouterr().out
    prompt = output_path.read_text(encoding="utf-8")
    assert exit_code == 0
    assert "Repair prompt:" in output
    assert "ITEM_ACQUIRED:item_missing_relic" in prompt
    assert "Output exactly one complete corrected WorldContract JSON object" in prompt


def test_review_world_patch_tool_accepts_valid_patch(tmp_path, capsys, world):
    world_path = tmp_path / "world.json"
    proposal_path = tmp_path / "patch.json"
    report_path = tmp_path / "patch_report.json"
    JsonStore().save_world(world_path, world)
    proposal_path.write_text(
        json.dumps(
            {
                "proposal_id": "proposal_elias_attitude",
                "world_id": world.world_id,
                "source_layer": "dialogue",
                "reason": "Elias reacts to the restored bell.",
                "required_event_specs": [],
                "operations": [
                    {
                        "operation_type": "set_npc_attitude",
                        "anchor_id": "npc_elias_crow",
                        "target_kind": "npc",
                        "payload": {"attitude": "guarded"},
                        "proposed_event_type": "NPC_STATE_CHANGED",
                        "proposed_event_target_id": "npc_elias_crow",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    exit_code = review_world_patch_main([str(world_path), str(proposal_path), "--output", str(report_path)])

    output = capsys.readouterr().out
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert "WorldPatchProposal: ACCEPTED" in output
    assert report["accepted"] is True
    assert report["status"] == "accepted"
    assert not (tmp_path / "save.json").exists()
    assert not (tmp_path / "events.json").exists()


def test_review_world_patch_tool_rejects_invalid_patch(tmp_path, capsys, world):
    world_path = tmp_path / "world.json"
    proposal_path = tmp_path / "patch.json"
    JsonStore().save_world(world_path, world)
    proposal_path.write_text(
        json.dumps(
            {
                "proposal_id": "proposal_bad_patch",
                "world_id": world.world_id,
                "reason": "Bad patch.",
                "operations": [
                    {
                        "operation_type": "add_room_detail",
                        "anchor_id": "room_missing",
                        "target_kind": "room",
                        "payload": {"description": "A false detail."},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    exit_code = review_world_patch_main([str(world_path), str(proposal_path)])

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "WorldPatchProposal: REJECTED" in output
    assert "room_missing" in output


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
