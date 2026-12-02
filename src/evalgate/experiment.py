"""Preflight recorded experiment spend before any new dispatch."""

import hashlib
import json
import os
from pathlib import Path

from evalgate.jsonio import parse_json
from evalgate.runs import finite_number, load_run


def preflight_artifacts(
    dataset: Path,
    paths: list[Path],
    request_cap: int,
    cost_cap: float,
    ledger: Path,
    acknowledged: dict[str, str] | None = None,
) -> tuple[set[Path], int, float]:
    """Reject holes and unknown attempts, and count all known earlier spending."""
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            entry = parse_json(line)
            if not isinstance(entry, dict) or set(entry) != {"reserved_run"}:
                raise ValueError("invalid dispatch ledger")
            name = entry["reserved_run"]
            if not isinstance(name, str) or Path(name).name != name:
                raise ValueError("invalid dispatch ledger path")
            if not (ledger.parent / name).exists():
                raise ValueError(
                    "reserved run missing; prior spend unknown, manual review required"
                )
    existing: set[Path] = set()
    requests = 0
    cost = 0.0
    missing = False
    for path in paths:
        journal = path.with_suffix(path.suffix + ".journal.jsonl")
        if not path.exists():
            if journal.exists():
                raise ValueError("orphan journal: prior attempts require manual review")
            missing = True
            continue
        if missing:
            raise ValueError("gap in experiment artifacts; inspect prior spend before continuing")
        run, _ = load_run(path, dataset)
        if run.provider.get("kind") != "groq":
            raise ValueError("existing paid artifact must identify Groq provider")
        if any(item.error and item.error != "invalid_output" for item in run.outcomes):
            expected_hash = (acknowledged or {}).get(path.name)
            if expected_hash != hashlib.sha256(path.read_bytes()).hexdigest():
                raise ValueError("existing run has unacknowledged failures; manual review required")
        if not {"requests_attempted", "conservative_reserved_usd"} <= set(run.provider):
            raise ValueError("missing paid telemetry; prior spending cannot be counted as zero")
        count = run.provider["requests_attempted"]
        if type(count) is not int or count < 0:
            raise ValueError("invalid recorded request count")
        attempted = sum(
            not (item.response_metadata and item.response_metadata.get("attempted") is False)
            for item in run.outcomes
        )
        if count != attempted:
            raise ValueError("recorded request count disagrees with dispatched outcomes")
        requests += count
        cost += finite_number(
            run.provider["conservative_reserved_usd"], "recorded reservation", 0, 5
        )
        existing.add(path)
    if requests > request_cap or cost > cost_cap:
        raise ValueError("existing evidence already exceeds experiment caps")
    return existing, requests, cost


def reserve_dispatch(ledger: Path, output: Path) -> None:
    """Retain a separate dispatch intent if output and journal are accidentally lost."""
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8", newline="\n") as destination:
        destination.write(json.dumps({"reserved_run": output.name}) + "\n")
        destination.flush()
        os.fsync(destination.fileno())
