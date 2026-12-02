"""Dataset integrity and reproducible baseline checks."""

import json
import runpy
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from evalgate.dataset import load_cases, validate_splits
from evalgate.report import baseline_report

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "support-v1.jsonl"


def test_fixture_bytes_are_reproducible() -> None:
    renderer = runpy.run_path(str(ROOT / "tools" / "build_fixtures.py"))["render"]
    assert renderer() == DATA.read_bytes()


def test_dataset_composition() -> None:
    cases = load_cases(DATA)
    assert Counter(c.split for c in cases) == {
        "train": 12,
        "validation": 12,
        "test": 200,
        "drift": 12,
    }
    held_out = [c for c in cases if c.split == "test"]
    assert len({c.scenario_id for c in held_out}) == 50
    assert Counter(c.slice for c in held_out) == {"normal": 100, "edge": 50, "adversarial": 50}


def test_duplicate_ids_and_scenario_leakage_fail() -> None:
    case = load_cases(DATA)[0]
    with pytest.raises(ValueError, match="duplicate case ID"):
        validate_splits([case, case])
    with pytest.raises(ValueError, match="scenario crosses splits"):
        validate_splits([case, replace(case, case_id="new", split="train")])


def test_near_duplicate_across_splits_fails() -> None:
    case = load_cases(DATA)[0]
    duplicate = replace(
        case,
        case_id="new",
        scenario_id="new",
        split="train",
        text=case.text.replace("ORD-100001", "ORD-999999"),
    )
    with pytest.raises(ValueError, match="near duplicate"):
        validate_splits([case, duplicate])


@pytest.mark.parametrize(
    "mutation",
    [
        {"split": "bogus"},
        {"task_version": "bogus"},
        {"text": 123},
        {"expected": {"intent": "refund", "order_id": "ORD-999999"}},
        {"slice": "drift"},
        {"unexpected": True},
    ],
)
def test_malformed_records_fail(tmp_path: Path, mutation: dict[str, object]) -> None:
    row = json.loads(DATA.read_text().splitlines()[0])
    row.update(mutation)
    path = tmp_path / "invalid.jsonl"
    path.write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(ValueError):
        load_cases(path)


def test_empty_and_duplicate_json_fail(tmp_path: Path) -> None:
    path = tmp_path / "invalid.jsonl"
    path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_cases(path)
    path.write_text('{"case_id":"a","case_id":"b"}', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_cases(path)


def test_report_is_reproducible_and_complete() -> None:
    report = baseline_report(DATA)
    assert len(report["cases"]) == 236
    assert report == json.loads((ROOT / "results" / "baseline-v1.json").read_text())


def test_runner_does_not_invent_dataset_provenance(tmp_path: Path) -> None:
    # A schema-compatible file can have completely different data origins.
    rows = [json.loads(line) for line in DATA.read_text().splitlines()]
    rows[0]["text"] += " Please respond soon."
    path = tmp_path / "external.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    assert baseline_report(path)["data_kind"] == "unknown"
