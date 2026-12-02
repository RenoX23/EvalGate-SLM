"""Dashboard boundaries and live spending controls, without provider network calls."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from evalgate.dashboard import Study, create_app
from evalgate.live_budget import LiveBudget
from evalgate.providers import Completion, ProviderError

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def study() -> Study:
    return Study(ROOT)


@pytest.fixture
def client(study: Study, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr("evalgate.dashboard.groq_api_key", lambda *args: "test-only-private-key")
    app = create_app(ROOT, live_enabled=True, budget_path=tmp_path / "budget.db", study=study)
    return TestClient(app, base_url="http://localhost")


def test_recorded_study_and_private_files(client: TestClient) -> None:
    assert client.get("/api/health").json()["status"] == "ok"
    response = client.get("/api/study")
    assert response.status_code == 200
    assert len(response.json()["runs"]) == 15
    assert response.json()["requests"] == 788
    assert "test-only-private-key" not in response.text
    assert client.get("/.env").status_code == 404
    assert client.get("/api/cases/unknown").status_code == 404


def test_interrupted_cases_are_not_scored_as_attempts(client: TestClient) -> None:
    rows = client.get("/api/cases/20b-v1-test").json()
    assert len(rows) == 200
    skipped = [row for row in rows if not row["attempted"]]
    assert len(skipped) == 108
    assert all(row["score"] is None and row["elapsed_seconds"] is None for row in skipped)


def test_gate_reuses_real_python_policy(client: TestClient) -> None:
    body = {"baseline": "rules-test", "candidate": "120b-v1-test"}
    assert client.post("/api/gate", json=body).json()["passed"] is True
    body["candidate"] = "20b-v1-test"
    result = client.post(
        "/api/gate", json={**body, "min_joint": 0, "min_schema": 0, "max_drop": 1}
    ).json()
    assert result["passed"] is False
    assert result["paired_joint_delta"] is None


@pytest.mark.parametrize(
    "mutation",
    [
        {"candidate": "../../.env"},
        {"candidate": "rules-validation"},
        {"min_schema": True},
        {"min_joint": -1},
        {"max_drop": 2},
        {"unexpected": 1},
    ],
)
def test_bad_gate_values_are_rejected(client: TestClient, mutation: dict[str, object]) -> None:
    body = {"baseline": "rules-test", "candidate": "120b-v1-test", **mutation}
    assert client.post("/api/gate", json=body).status_code == 422


def test_nonfinite_policy_does_not_echo_invalid_input(client: TestClient) -> None:
    response = client.post(
        "/api/gate",
        content='{"baseline":"rules-test","candidate":"120b-v1-test","min_joint":NaN}',
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422
    assert "NaN" not in response.text


class FakeProvider:
    def __init__(self, *args: object, **kwargs: object) -> None:
        pass

    def complete(self, *args: object, **kwargs: object) -> Completion:
        return Completion(
            '{"intent":"refund","order_id":"ORD-100001"}', 30, 12, {"finish_reason": "stop"}
        )


def test_live_sample_is_a_diagnostic_not_benchmark(
    client: TestClient, study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("evalgate.dashboard.GroqProvider", FakeProvider)
    case = study.cases["test-001-0"]
    body = {
        "model": "openai/gpt-oss-20b",
        "prompt": "v1",
        "message": case.text,
        "sample_id": case.case_id,
    }
    response = client.post("/api/playground", json=body)
    assert response.status_code == 200
    result = response.json()
    assert result["schema_valid"] and result["matches_expected"]
    assert result["cost_usd"] is None and result["budget"]["requests_used"] == 1
    assert "test-only-private-key" not in response.text
    body["message"] = "A new custom support request"
    result = client.post("/api/playground", json=body).json()
    assert result["expected"] is None and result["matches_expected"] is None
    assert study.cases[case.case_id].text == case.text


@pytest.mark.parametrize("failure", ["invalid_output", "timeout", "authentication_error"])
def test_live_failures_remain_reserved(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    class FailedProvider(FakeProvider):
        def complete(self, *args: object, **kwargs: object) -> Completion:
            raise ProviderError(failure)

    monkeypatch.setattr("evalgate.dashboard.GroqProvider", FailedProvider)
    result = client.post(
        "/api/playground",
        json={"model": "openai/gpt-oss-20b", "prompt": "v1", "message": "synthetic refund request"},
    ).json()
    assert result["error"] == failure and not result["schema_valid"]
    assert result["budget"]["requests_used"] == 1


def test_disabled_live_never_loads_key(
    study: Study, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object) -> str:
        raise AssertionError("read-only mode must not load a credential")

    monkeypatch.setattr("evalgate.dashboard.groq_api_key", forbidden)
    client = TestClient(
        create_app(ROOT, False, tmp_path / "disabled.db", study), base_url="http://localhost"
    )
    assert not client.get("/api/playground").json()["enabled"]
    assert (
        client.post(
            "/api/playground",
            json={"model": "openai/gpt-oss-20b", "prompt": "v1", "message": "test"},
        ).status_code
        == 503
    )


@pytest.mark.parametrize(
    "mutation",
    [
        {"model": "arbitrary-model"},
        {"prompt": "unknown"},
        {"message": ""},
        {"message": " "},
        {"message": "x" * 8001},
        {"custom_prompt": "x" * 6001},
        {"api_key": "never-accepted"},
    ],
)
def test_invalid_live_input_cannot_dispatch(
    client: TestClient, mutation: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("invalid input reached provider")

    monkeypatch.setattr("evalgate.dashboard.GroqProvider", forbidden)
    body = {"model": "openai/gpt-oss-20b", "prompt": "v1", "message": "test", **mutation}
    assert client.post("/api/playground", json=body).status_code == 422
    assert client.get("/api/playground").json()["budget"]["requests_used"] == 0


def test_daily_reservations_are_persistent_and_atomic(tmp_path: Path) -> None:
    path = tmp_path / "budget.db"
    budget = LiveBudget(path, requests_per_day=3, usd_per_day=1)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: budget.reserve(0.001), range(12)))
    assert sum(results) == 3
    assert LiveBudget(path).status()["requests_used"] == 3


def test_dollar_cap_rejects_before_request_cap(tmp_path: Path) -> None:
    budget = LiveBudget(tmp_path / "budget.db", requests_per_day=25, usd_per_day=0.05)
    assert budget.reserve(0.03)
    assert not budget.reserve(0.03)
    assert budget.status()["requests_used"] == 1


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_invalid_reservation_rejected(tmp_path: Path, value: float) -> None:
    with pytest.raises(ValueError):
        LiveBudget(tmp_path / "budget.db").reserve(value)


def test_public_demo_cannot_enable_inference_or_write_budget(
    study: Study, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("public demo touched a credential, provider or writable budget")

    monkeypatch.setenv("EVALGATE_ENABLE_LIVE", "1")
    monkeypatch.setattr("evalgate.dashboard.groq_api_key", forbidden)
    monkeypatch.setattr("evalgate.dashboard.GroqProvider", forbidden)
    monkeypatch.setattr("evalgate.dashboard.LiveBudget", forbidden)
    client = TestClient(
        create_app(
            ROOT,
            True,
            tmp_path / "must-not-exist.db",
            study,
            public_demo=True,
            allowed_hosts=["evalgate-slm.vercel.app"],
        ),
        base_url="https://evalgate-slm.vercel.app",
    )
    config = client.get("/api/playground").json()
    assert config["public_demo"] and not config["enabled"]
    assert config["budget"] is None
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/study").status_code == 200
    assert (
        client.post(
            "/api/playground",
            json={"model": "openai/gpt-oss-20b", "prompt": "v1", "message": "test"},
        ).status_code
        == 503
    )
    assert not (tmp_path / "must-not-exist.db").exists()
    body = {"baseline": "rules-test", "candidate": "120b-v1-test"}
    assert client.post(
        "/api/gate", json=body, headers={"origin": "https://evalgate-slm.vercel.app"}
    ).json()["passed"]
    assert (
        client.post(
            "/api/gate", json=body, headers={"origin": "https://attacker.example"}
        ).status_code
        == 403
    )
    assert client.get("/api/health", headers={"host": "other.vercel.app"}).status_code == 400


def test_disabled_mode_does_not_report_fabricated_zero_usage(study: Study, tmp_path: Path) -> None:
    path = tmp_path / "existing.db"
    budget = LiveBudget(path)
    assert budget.reserve(0.01)
    client = TestClient(create_app(ROOT, False, path, study), base_url="http://localhost")
    assert client.get("/api/playground").json()["budget"] is None
    assert budget.status()["requests_used"] == 1


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "attacker.example"},
        {"origin": "https://attacker.example"},
        {"origin": "null"},
        {"origin": "http://localhost:9999"},
        {"origin": "http://localhost:invalid"},
    ],
)
def test_foreign_browser_requests_cannot_spend(
    client: TestClient, headers: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("foreign request reached provider")

    monkeypatch.setattr("evalgate.dashboard.GroqProvider", forbidden)
    response = client.post(
        "/api/playground",
        headers=headers,
        json={"model": "openai/gpt-oss-20b", "prompt": "v1", "message": "test"},
    )
    assert response.status_code in {400, 403}
    assert client.get("/api/playground").json()["budget"]["requests_used"] == 0


@pytest.mark.parametrize("origin", ["http://localhost", "http://localhost:5173"])
def test_local_browser_origin_is_accepted(
    client: TestClient, origin: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("evalgate.dashboard.GroqProvider", FakeProvider)
    response = client.post(
        "/api/playground",
        headers={"origin": origin},
        json={"model": "openai/gpt-oss-20b", "prompt": "v1", "message": "test"},
    )
    assert response.status_code == 200
