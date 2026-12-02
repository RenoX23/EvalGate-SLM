"""Execute providers and persist validated, label-free run artifacts."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from evalgate.dataset import SPLITS, Case, load_cases
from evalgate.jsonio import read_json
from evalgate.prompts import Prompt
from evalgate.providers import ERRORS, Provider, ProviderError
from evalgate.scoring import summarize
from evalgate.task import TASK_VERSION


@dataclass(frozen=True)
class Outcome:
    """One provider attempt; timing measures adapter execution, not always inference."""

    case_id: str
    raw: str | None
    error: str | None
    elapsed_seconds: float
    input_tokens: int | None
    output_tokens: int | None


@dataclass(frozen=True)
class Run:
    """Artifacts are reproducibility records, not authenticated attestations."""

    dataset_sha256: str
    split: str
    prompt: Prompt
    provider: dict[str, object]
    timeout_seconds: float
    started_at: str
    outcomes: tuple[Outcome, ...]

    def outcome_map(self) -> dict[str, tuple[str | None, str | None]]:
        """Expose raw outcomes to deterministic scorers."""
        return {item.case_id: (item.raw, item.error) for item in self.outcomes}


def summarize_run(run: Run, cases: list[Case]) -> dict[str, object]:
    """Distinguish measured adapter timing from unsupported token/cost estimates."""
    outcomes = run.outcome_map()
    elapsed = sorted(item.elapsed_seconds for item in run.outcomes)
    if not elapsed:
        raise ValueError("cannot summarize an empty run")
    usage: dict[str, int | None] = {}
    for name in ("input_tokens", "output_tokens"):
        values = [getattr(item, name) for item in run.outcomes]
        usage[name] = sum(values) if all(value is not None for value in values) else None
    return {
        "overall": summarize(cases, outcomes),
        "by_slice": {
            label: summarize(
                [c for c in cases if c.slice == label],
                {c.case_id: outcomes[c.case_id] for c in cases if c.slice == label},
            )
            for label in sorted({c.slice for c in cases})
        },
        "by_intent": {
            label: summarize(
                [c for c in cases if c.expected.intent == label],
                {c.case_id: outcomes[c.case_id] for c in cases if c.expected.intent == label},
            )
            for label in sorted({c.expected.intent for c in cases})
        },
        "timing": {
            "measurement": "adapter_wall_time",
            "provider_kind": run.provider["kind"],
            "p95_seconds": elapsed[math.ceil(0.95 * len(elapsed)) - 1],
            "ttft_seconds": None,
        },
        "usage": usage,
        "cost_usd": None,
    }


def finite_number(value: object, name: str, minimum: float, maximum: float) -> float:
    """Reject booleans, NaN and infinities as numeric configuration."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} exceeds numeric range") from exc
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return number


def selected_cases(path: Path, split: str) -> tuple[str, list[Case]]:
    """Verify a stable dataset snapshot and select a nonempty known split."""
    if split not in SPLITS:
        raise ValueError("unknown split")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    cases = [case for case in load_cases(path) if case.split == split]
    if not cases or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("empty selection or dataset changed while reading")
    return digest, cases


def execute(
    path: Path, split: str, prompt: Prompt, provider: Provider, timeout_seconds: float = 30
) -> Run:
    """Run each case once; provider failures become explicit zero-score attempts."""
    timeout = finite_number(timeout_seconds, "timeout_seconds", 0.001, 300)
    digest, cases = selected_cases(path, split)
    started_at = datetime.now(UTC).isoformat()
    outcomes: list[Outcome] = []
    for case in cases:
        started = perf_counter()
        raw: str | None = None
        error: str | None = None
        input_tokens: int | None = None
        output_tokens: int | None = None
        try:
            completion = provider.complete(case.case_id, prompt.system, case.text, timeout)
            if not isinstance(completion.text, str) or len(completion.text) > 16_384:
                raise ProviderError("provider_error")
            raw = completion.text
            input_tokens = _tokens(completion.input_tokens)
            output_tokens = _tokens(completion.output_tokens)
        except TimeoutError:
            error = "timeout"
        except ProviderError as exc:
            error = exc.category
        elapsed = perf_counter() - started
        if elapsed > timeout:
            raw, error = None, "timeout"
        outcomes.append(Outcome(case.case_id, raw, error, elapsed, input_tokens, output_tokens))
    return Run(digest, split, prompt, provider.metadata(), timeout, started_at, tuple(outcomes))


def save_run(run: Run, path: Path) -> None:
    """Refuse to overwrite prior evidence; interrupted files fail validation."""
    payload = {
        "format_version": 1,
        "task_version": TASK_VERSION,
        "dataset_sha256": run.dataset_sha256,
        "split": run.split,
        "prompt": {**asdict(run.prompt), "sha256": run.prompt.sha256},
        "provider": run.provider,
        "timeout_seconds": run.timeout_seconds,
        "started_at": run.started_at,
        "outcomes": [asdict(item) for item in run.outcomes],
    }
    text = json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as destination:
        destination.write(text)


def _tokens(value: object) -> int | None:
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("token count must be null or a nonnegative integer")
    return value


def _string(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("expected nonempty string")
    return value


def load_run(path: Path, dataset: Path) -> tuple[Run, list[Case]]:
    """Validate identity, every attempted case, and metadata before any comparison."""
    row = read_json(path)
    fields = {
        "format_version",
        "task_version",
        "dataset_sha256",
        "split",
        "prompt",
        "provider",
        "timeout_seconds",
        "started_at",
        "outcomes",
    }
    if not isinstance(row, dict) or set(row) != fields:
        raise ValueError("unexpected run fields")
    if type(row["format_version"]) is not int or row["format_version"] != 1:
        raise ValueError("unsupported run format")
    if row["task_version"] != TASK_VERSION:
        raise ValueError("incompatible task version")
    split = _string(row["split"])
    digest, cases = selected_cases(dataset, split)
    if row["dataset_sha256"] != digest:
        raise ValueError("dataset hash does not match")
    prompt_row = row["prompt"]
    if not isinstance(prompt_row, dict) or set(prompt_row) != {"version", "system", "sha256"}:
        raise ValueError("invalid prompt identity")
    prompt = Prompt(_string(prompt_row["version"]), _string(prompt_row["system"]))
    if prompt.sha256 != prompt_row["sha256"]:
        raise ValueError("prompt hash does not match")
    provider = row["provider"]
    if not isinstance(provider, dict) or not {"kind", "model", "parameters"} <= set(provider):
        raise ValueError("missing provider metadata")
    _string(provider["kind"])
    _string(provider["model"])
    if not isinstance(provider["parameters"], dict):
        raise ValueError("provider parameters must be an object")
    timeout = finite_number(row["timeout_seconds"], "timeout_seconds", 0.001, 300)
    started_at = _string(row["started_at"])
    try:
        timestamp = datetime.fromisoformat(started_at)
        if timestamp.tzinfo is None:
            raise ValueError("run timestamp needs a timezone")
    except ValueError as exc:
        raise ValueError("invalid run timestamp") from exc
    records = row["outcomes"]
    if not isinstance(records, list):
        raise ValueError("outcomes must be a list")
    outcomes: list[Outcome] = []
    ids: set[str] = set()
    for item in records:
        if not isinstance(item, dict) or set(item) != {
            "case_id",
            "raw",
            "error",
            "elapsed_seconds",
            "input_tokens",
            "output_tokens",
        }:
            raise ValueError("unexpected outcome fields")
        case_id = _string(item["case_id"])
        if case_id in ids:
            raise ValueError("duplicate outcome ID")
        ids.add(case_id)
        raw, error = item["raw"], item["error"]
        if error is not None:
            if not isinstance(error, str) or error not in ERRORS or raw is not None:
                raise ValueError("invalid failed outcome")
        elif not isinstance(raw, str) or len(raw) > 16_384:
            raise ValueError("invalid raw output")
        elapsed = finite_number(item["elapsed_seconds"], "elapsed_seconds", 0, 86400)
        if elapsed > timeout and error != "timeout":
            raise ValueError("overdue attempt must be marked timeout")
        outcomes.append(
            Outcome(
                case_id,
                raw,
                error,
                elapsed,
                _tokens(item["input_tokens"]),
                _tokens(item["output_tokens"]),
            )
        )
    if ids != {case.case_id for case in cases}:
        raise ValueError("run case IDs do not exactly match the selected split")
    return Run(digest, split, prompt, provider, timeout, started_at, tuple(outcomes)), cases
