"""Local dashboard API over immutable experiment artifacts and bounded live calls."""

import hashlib
import os
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Any, Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from evalgate.config import groq_api_key
from evalgate.dataset import load_cases
from evalgate.gate import Policy, compare
from evalgate.groq import PRICING, GroqProvider
from evalgate.jsonio import parse_json, read_json
from evalgate.live_budget import LiveBudget
from evalgate.prompts import PROMPTS, get_prompt
from evalgate.providers import ProviderError
from evalgate.runs import load_run
from evalgate.scoring import score
from evalgate.task import Prediction


class GateRequest(BaseModel):
    """Only saved run IDs and numeric policy values enter the gate."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    baseline: str = Field(max_length=80)
    candidate: str = Field(max_length=80)
    min_joint: float = Field(default=0.90, ge=0, le=1, strict=True)
    min_schema: float = Field(default=0.99, ge=0, le=1, strict=True)
    max_drop: float = Field(default=0, ge=0, le=1, strict=True)


class LiveRequest(BaseModel):
    """One synthetic message, never a batch or an arbitrary remote endpoint."""

    model_config = ConfigDict(extra="forbid")
    model: Literal["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
    prompt: Literal["v1", "v2", "v3"]
    message: str = Field(min_length=1, max_length=8000)
    custom_prompt: str | None = Field(default=None, min_length=1, max_length=6000)
    sample_id: str | None = Field(default=None, max_length=80)


class Study:
    """Validate data once; expose identifiers rather than filesystem paths."""

    def __init__(self, root: Path) -> None:
        self.dataset = root / "data/support-v1.jsonl"
        self.folder = root / "results/experiments/phase3-v1"
        raw = read_json(self.folder / "summary.json")
        if not isinstance(raw, dict) or not isinstance(raw.get("runs"), list):
            raise ValueError("invalid recorded study")
        if hashlib.sha256(self.dataset.read_bytes()).hexdigest() != raw["dataset_sha256"]:
            raise ValueError("study dataset hash mismatch")
        self.summary = raw
        self.cases = {case.case_id: case for case in load_cases(self.dataset)}
        self.paths: dict[str, Path] = {}
        self.runs: dict[str, Any] = {}
        self.records: list[dict[str, Any]] = []
        for record in raw["runs"]:
            filename = record["file"]
            if not isinstance(filename, str) or Path(filename).name != filename:
                raise ValueError("invalid recorded run name")
            path = self.folder / filename
            if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
                raise ValueError("recorded run hash mismatch")
            run, _ = load_run(path, self.dataset)
            run_id = path.stem
            self.paths[run_id] = path
            self.runs[run_id] = run
            self.records.append({**record, "id": run_id, "prompt_text": run.prompt.system})

    def case_rows(self, run_id: str) -> list[dict[str, Any]]:
        """Return inspectable raw outcomes with the canonical expected labels."""
        if run_id not in self.runs:
            raise HTTPException(404, "Unknown run")
        run = self.runs[run_id]
        rows = []
        for outcome in run.outcomes:
            case = self.cases[outcome.case_id]
            attempted = not (
                outcome.response_metadata and outcome.response_metadata.get("attempted") is False
            )
            result = score(case, outcome.raw, outcome.error)
            rows.append(
                {
                    "id": case.case_id,
                    "scenario": case.scenario_id,
                    "slice": case.slice,
                    "text": case.text,
                    "expected": asdict(case.expected),
                    "raw": outcome.raw,
                    "error": outcome.error,
                    "attempted": attempted,
                    "score": asdict(result) if attempted else None,
                    "elapsed_seconds": outcome.elapsed_seconds if attempted else None,
                    "input_tokens": outcome.input_tokens,
                    "output_tokens": outcome.output_tokens,
                }
            )
        return rows


def create_app(
    root: Path | None = None,
    live_enabled: bool | None = None,
    budget_path: Path | None = None,
    study: Study | None = None,
    public_demo: bool = False,
    allowed_hosts: list[str] | None = None,
) -> FastAPI:
    """Serve the approved local workbench; live use is explicitly enabled by operator."""
    project = (root or Path(os.environ.get("EVALGATE_ROOT", "."))).resolve()
    study = study or Study(project)
    live = not public_demo and (
        live_enabled if live_enabled is not None else os.environ.get("EVALGATE_ENABLE_LIVE") == "1"
    )
    budget = LiveBudget(budget_path or project / "runtime/playground.sqlite3") if live else None
    live_lock = Lock()
    app = FastAPI(title="EvalGate Observatory", docs_url=None, redoc_url=None)
    hosts = allowed_hosts or ["localhost", "127.0.0.1", "[::1]"]
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.middleware("http")
    async def local_origin(request: Request, call_next: Any) -> Any:
        # Loopback binding alone does not stop browser DNS rebinding or foreign origins.
        origin = request.headers.get("origin")
        if request.method not in {"GET", "HEAD", "OPTIONS"} and origin is not None:
            try:
                source = urlsplit(origin)
                local = (
                    source.scheme == "http"
                    and source.hostname in {"localhost", "127.0.0.1", "::1"}
                    and (source.port or 80) in {request.url.port or 80, 5173}
                    and source.path == ""
                    and not source.query
                    and not source.fragment
                )
                hosted = (
                    public_demo
                    and source.scheme == "https"
                    and source.netloc == request.headers.get("host")
                    and source.hostname in hosts
                    and source.path == ""
                    and not source.query
                    and not source.fragment
                    and source.username is None
                )
                allowed = local or hosted
            except ValueError:
                allowed = False
            if not allowed:
                return JSONResponse(status_code=403, content={"detail": "Foreign origin rejected"})
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Do not echo submitted text, credentials or non-finite numeric values.
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Invalid request values",
                "errors": [
                    {"location": error["loc"], "message": error["msg"], "type": error["type"]}
                    for error in exc.errors()
                ],
            },
        )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "study": "phase3-v1"}

    @app.get("/api/study")
    def recorded_study() -> dict[str, Any]:
        return {
            "runs": study.records,
            "comparisons": study.summary["paired_comparisons"],
            "dataset_sha256": study.summary["dataset_sha256"],
            "requests": 788,
            "case_count": 200,
            "scenario_groups": 50,
            "prompts": {name: get_prompt(name).system for name in PROMPTS},
        }

    @app.get("/api/cases/{run_id}")
    def cases(run_id: str) -> list[dict[str, Any]]:
        return study.case_rows(run_id)

    @lru_cache(maxsize=128)
    def gated(
        baseline: str, candidate: str, joint: float, schema: float, drop: float
    ) -> dict[str, object]:
        return compare(
            study.dataset,
            study.paths[baseline],
            study.paths[candidate],
            Policy(min_joint=joint, min_schema=schema, max_drop=drop),
        )

    @app.post("/api/gate")
    def gate(body: GateRequest) -> dict[str, object]:
        if any(
            name not in study.paths or study.runs[name].split != "test"
            for name in (body.baseline, body.candidate)
        ):
            raise HTTPException(422, "Select recorded held-out runs")
        return gated(body.baseline, body.candidate, body.min_joint, body.min_schema, body.max_drop)

    @app.get("/api/playground")
    def playground_config() -> dict[str, Any]:
        configured = False
        if live:
            try:
                configured = bool(groq_api_key(project / ".env"))
            except (ValueError, OSError):
                configured = False
        return {
            "enabled": live and configured,
            "budget": budget.status() if budget else None,
            "public_demo": public_demo,
            "models": list(PRICING),
            "max_message_chars": 8000,
            "note": "Local single-case experiment; never changes the recorded benchmark.",
        }

    @app.post("/api/playground")
    def playground(body: LiveRequest) -> dict[str, Any]:
        if not live or budget is None:
            raise HTTPException(503, "Live requests are disabled by the local operator")
        if not body.message.strip():
            raise HTTPException(422, "Enter a support message")
        if not live_lock.acquire(blocking=False):
            raise HTTPException(429, "A live request is already running; try again shortly")
        try:
            try:
                key = groq_api_key(project / ".env")
            except (ValueError, OSError) as exc:
                raise HTTPException(503, "Provider key is not configured") from exc
            system = (
                body.custom_prompt
                if body.custom_prompt is not None
                else get_prompt(body.prompt).system
            )
            input_price, output_price = PRICING[body.model]
            reservation = (
                (len(system.encode()) + len(body.message.encode()) + 256) * input_price
                + 512 * output_price
            ) / 1_000_000
            if not budget.reserve(reservation):
                raise HTTPException(429, "The shared daily playground limit has been reached")
            provider = GroqProvider(key, body.model, 1, 0.02, interval_seconds=0)
            started = perf_counter()
            raw_text = None
            error = None
            usage: dict[str, int | None] = {"input_tokens": None, "output_tokens": None}
            try:
                completion = provider.complete("playground", system, body.message, 20)
                raw_text = completion.text
                usage = {
                    "input_tokens": completion.input_tokens,
                    "output_tokens": completion.output_tokens,
                }
                if (
                    completion.response_metadata
                    and completion.response_metadata.get("finish_reason") != "stop"
                ):
                    error = "provider_error"
            except ProviderError as exc:
                error = exc.category
            except TimeoutError:
                error = "timeout"
            parsed = None
            schema_valid = False
            if raw_text is not None and error is None:
                try:
                    parsed = asdict(Prediction.from_dict(parse_json(raw_text)))
                    schema_valid = True
                except ValueError:
                    schema_valid = False
            expected = None
            matches_expected = None
            if (
                body.sample_id is not None
                and body.sample_id in study.cases
                and study.cases[body.sample_id].text == body.message
            ):
                case = study.cases[body.sample_id]
                expected = asdict(case.expected)
                matches_expected = score(case, raw_text, error).joint_correct
            return {
                "raw": raw_text,
                "parsed": parsed,
                "error": error,
                "schema_valid": schema_valid,
                "expected": expected,
                "matches_expected": matches_expected,
                "usage": usage,
                "elapsed_seconds": perf_counter() - started,
                "cost_usd": None,
                "budget": budget.status(),
                "label": "Single-case diagnostic, not benchmark evidence",
            }
        finally:
            live_lock.release()

    assets = project / "web/dist"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets / "assets"), name="assets")

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(assets / "index.html")

    return app
