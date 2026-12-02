"""Provider safety and response handling without real network or credentials."""

import json
from pathlib import Path

import pytest

from evalgate.config import groq_api_key
from evalgate.groq import GroqProvider, _post
from evalgate.providers import ProviderError


def test_literal_env_loading_and_precedence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    path = tmp_path / ".env"
    path.write_text('# local\nGROQ_API_KEY="fake-test-credential"\n', encoding="utf-8")
    assert groq_api_key(path) == "fake-test-credential"
    monkeypatch.setenv("GROQ_API_KEY", "process-test-credential")
    assert groq_api_key(path) == "process-test-credential"


@pytest.mark.parametrize(
    "content",
    [
        "",
        "GROQ_API_KEY=",
        "GROQ_API_KEY=a\nGROQ_API_KEY=b",
        "GROQ_API_KEY='bad",
        "GROQ_API_KEY=bad token",
        "GROQ_API_KEY=nonascii-ñ",
    ],
)
def test_invalid_env_is_sanitized(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    path = tmp_path / ".env"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError) as failure:
        groq_api_key(path)
    assert content not in str(failure.value) or not content


@pytest.mark.parametrize(
    "options",
    [
        {"model": "unknown"},
        {"max_requests": 0},
        {"max_requests": True},
        {"max_cost_usd": float("nan")},
        {"max_cost_usd": 6},
        {"interval_seconds": float("inf")},
        {"max_completion_tokens": 0},
    ],
)
def test_invalid_provider_config(options: dict[str, object]) -> None:
    values = {
        "key": "test-only",
        "model": "openai/gpt-oss-20b",
        "max_requests": 4,
        "max_cost_usd": 0.25,
        **options,
    }
    with pytest.raises(ValueError):
        GroqProvider(**values)


def response() -> dict[str, object]:
    return {
        "model": "openai/gpt-oss-20b",
        "id": "request-1",
        "system_fingerprint": "test",
        "choices": [
            {
                "message": {
                    "content": '{"intent":"other","order_id":null}',
                    "reasoning": "private reasoning should never be stored",
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10},
    }


def test_wire_parameters_usage_and_no_secret_logging(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_post(
        key: str, payload: dict[str, object], timeout: float
    ) -> tuple[object, dict[str, str]]:
        assert key == "sensitive-test-key"
        captured.update(payload)
        assert 0 < timeout <= 30
        return response(), {"x-ratelimit-limit-tokens": "8000"}

    monkeypatch.setattr("evalgate.groq._post", fake_post)
    provider = GroqProvider("sensitive-test-key", "openai/gpt-oss-20b", 1, 0.25, 0)
    completion = provider.complete("case", "system", "user", 30)
    assert completion.input_tokens == 20 and completion.output_tokens == 10
    assert captured["seed"] == 0 and captured["include_reasoning"] is False
    assert captured["response_format"] == {"type": "json_object"}
    assert "expected" not in json.dumps(captured)
    serialized = json.dumps(provider.metadata()) + repr(completion)
    assert "sensitive-test-key" not in serialized and "private reasoning" not in serialized


def test_request_and_cost_caps_prevent_network(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    def fake_post(*args: object) -> tuple[object, dict[str, str]]:
        nonlocal calls
        calls += 1
        return response(), {}

    monkeypatch.setattr("evalgate.groq._post", fake_post)
    provider = GroqProvider("test", "openai/gpt-oss-20b", 1, 0.25, 0)
    provider.complete("a", "system", "user", 30)
    with pytest.raises(ProviderError, match="budget_exceeded") as failure:
        provider.complete("b", "system", "user", 30)
    assert failure.value.stop_run and calls == 1
    provider = GroqProvider("test", "openai/gpt-oss-20b", 1, 0.00000001, 0)
    with pytest.raises(ProviderError, match="budget_exceeded"):
        provider.complete("c", "system", "user", 30)
    assert calls == 1


@pytest.mark.parametrize("mutation", ["model", "choices", "usage", "tokens"])
def test_malformed_wire_response(monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    body = response()
    if mutation == "model":
        body["model"] = "unexpected-model"
    elif mutation == "choices":
        body["choices"] = []
    elif mutation == "usage":
        body["usage"] = "wrong"
    else:
        body["usage"] = {"prompt_tokens": True}
    monkeypatch.setattr("evalgate.groq._post", lambda *args: (body, {}))
    provider = GroqProvider("test", "openai/gpt-oss-20b", 1, 0.25, 0)
    with pytest.raises(ProviderError, match="provider_error"):
        provider.complete("a", "system", "user", 30)


@pytest.mark.parametrize("status", [302, 400, 401, 403, 404, 429, 500])
def test_http_client_errors_stop_batch(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    class Socket:
        def settimeout(self, seconds: float) -> None:
            assert seconds > 0

    class Response:
        done = False

        def read1(self, count: int) -> bytes:
            if self.done:
                return b""
            self.done = True
            return b"{}"

    response = Response()
    response.status = status

    class Connection:
        sock = Socket()

        def connect(self) -> None:
            pass

        def request(self, *args: object, **kwargs: object) -> None:
            pass

        def getresponse(self) -> Response:
            return response

        def close(self) -> None:
            pass

    monkeypatch.setattr("evalgate.groq.http.client.HTTPSConnection", lambda *a, **kw: Connection())
    with pytest.raises(ProviderError) as failure:
        _post("fake-key", {}, 10)
    assert failure.value.stop_run == (status < 500)


def test_json_rejection_records_only_safe_code(monkeypatch: pytest.MonkeyPatch) -> None:
    class Socket:
        def settimeout(self, seconds: float) -> None:
            assert seconds > 0

    class Response:
        status = 400

        def __init__(self) -> None:
            body = json.dumps(
                {
                    "error": {
                        "code": "json_validate_failed",
                        "message": "sensitive reflected data",
                        "failed_generation": "private generation",
                    }
                }
            ).encode()
            self.chunks = iter([body[:7], body[7:31], body[31:], b""])

        def read1(self, count: int) -> bytes:
            return next(self.chunks)

    class Connection:
        sock = Socket()

        def connect(self) -> None:
            pass

        def request(self, *args: object, **kwargs: object) -> None:
            pass

        def getresponse(self) -> Response:
            return Response()

        def close(self) -> None:
            pass

    monkeypatch.setattr("evalgate.groq.http.client.HTTPSConnection", lambda *a, **kw: Connection())
    with pytest.raises(ProviderError) as failure:
        _post("test-key", {}, 10)
    assert failure.value.category == "invalid_output" and not failure.value.stop_run
    assert failure.value.metadata == {"http_status": 400, "provider_code": "json_validate_failed"}
    assert "private" not in repr(failure.value.metadata)


def test_network_failure_timing_is_retained(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(*args: object) -> tuple[object, dict[str, str]]:
        raise ProviderError(
            "invalid_output", metadata={"http_status": 400, "provider_code": "json_validate_failed"}
        )

    monkeypatch.setattr("evalgate.groq._post", fake_post)
    provider = GroqProvider("test", "openai/gpt-oss-20b", 1, 0.25, 0)
    with pytest.raises(ProviderError) as failure:
        provider.complete("a", "system", "user", 30)
    assert failure.value.metadata["network_seconds"] >= 0
    assert failure.value.metadata["provider_code"] == "json_validate_failed"
