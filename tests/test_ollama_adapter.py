from __future__ import annotations

import json
import urllib.error
import urllib.request

from backend.generation.ollama import OllamaAdapter
from backend.models.generation import GenerationRequest


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class FakeHTTPError(urllib.error.HTTPError):
    def __init__(self) -> None:
        super().__init__(
            url="http://ollama.test/api/chat",
            code=500,
            msg="Internal Server Error",
            hdrs={},
            fp=None,
        )

    def read(self) -> bytes:
        return b'{"error":"invalid JSON schema in format"}'


def test_ollama_adapter_requests_json_mode(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse({"message": {"content": '{"world_id":"world_test"}'}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    adapter = OllamaAdapter("llama3", base_url="http://ollama.test", timeout_seconds=3)
    request = GenerationRequest(
        request_id="request_ollama",
        seed=99,
        prompt="Create a complete WorldContract.",
    )

    raw_output = adapter.generate_world(request)

    assert captured["url"] == "http://ollama.test/api/chat"
    assert captured["timeout"] == 3
    assert captured["payload"]["model"] == "llama3"
    assert captured["payload"]["messages"] == [{"role": "user", "content": request.prompt}]
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["format"] == "json"
    assert captured["payload"]["options"]["temperature"] == 0
    assert raw_output.model_name == "ollama:llama3"
    assert raw_output.text == '{"world_id":"world_test"}'
    assert raw_output.parameters["format"] == "json"
    assert raw_output.parameters["validated_schema"] == "WorldContract"


def test_ollama_adapter_includes_http_error_body(monkeypatch):
    def fake_urlopen(request, timeout):
        raise FakeHTTPError()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    adapter = OllamaAdapter("llama3", base_url="http://ollama.test")
    request = GenerationRequest(request_id="request_ollama_error", seed=99, prompt="Create JSON.")

    try:
        adapter.generate_world(request)
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("expected RuntimeError")

    assert "HTTP 500" in message
    assert "invalid JSON schema in format" in message
