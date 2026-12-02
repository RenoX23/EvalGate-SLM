"""Strict fixture loading and split integrity checks."""

import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from evalgate.task import TASK_VERSION, Prediction

SPLITS = ("train", "validation", "test", "drift")
SLICES = ("normal", "edge", "adversarial", "drift")


@dataclass(frozen=True)
class Case:
    """One labeled fixture and its scenario lineage."""

    case_id: str
    scenario_id: str
    split: str
    slice: str
    text: str
    expected: Prediction


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_cases(path: Path) -> list[Case]:
    """Read a complete fixture file, failing on malformed or inconsistent records."""
    cases: list[Case] = []
    fields = {"case_id", "scenario_id", "split", "slice", "text", "expected", "task_version"}
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            try:
                row = json.loads(line, object_pairs_hook=_unique_object)
                if not isinstance(row, dict) or set(row) != fields:
                    raise ValueError("unexpected case fields")
                for name in ("case_id", "scenario_id", "split", "slice", "text", "task_version"):
                    if not isinstance(row[name], str):
                        raise ValueError(f"{name} must be a string")
                if not row["case_id"].strip() or not row["scenario_id"].strip():
                    raise ValueError("IDs must be nonempty")
                if row["split"] not in SPLITS or row["slice"] not in SLICES:
                    raise ValueError("invalid split or slice")
                if (row["split"] == "drift") != (row["slice"] == "drift"):
                    raise ValueError("drift must be isolated")
                if row["task_version"] != TASK_VERSION or len(row["text"]) > 8000:
                    raise ValueError("unsupported task version or oversized text")
                expected = Prediction.from_dict(row["expected"])
                references = {
                    value.upper()
                    for value in re.findall(r"\bORD-[0-9]{6}\b", row["text"], re.IGNORECASE)
                }
                grounded_id = next(iter(references)) if len(references) == 1 else None
                if expected.order_id != grounded_id:
                    raise ValueError("expected order_id is not grounded in input")
                if (len(references) > 1 or not row["text"].strip()) and (
                    expected.intent != "needs_review"
                ):
                    raise ValueError("ambiguous input requires needs_review")
                cases.append(
                    Case(
                        row["case_id"],
                        row["scenario_id"],
                        row["split"],
                        row["slice"],
                        row["text"],
                        expected,
                    )
                )
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
    validate_splits(cases)
    return cases


def _normalized(text: str) -> str:
    text = re.sub(r"\bord-[0-9]{6}\b", "ORDER", text.lower())
    return " ".join(re.findall(r"\w+", text))


def validate_splits(cases: list[Case]) -> None:
    """Reject duplicate IDs, shared scenarios and likely cross-split duplicates."""
    if not cases:
        raise ValueError("dataset is empty")
    seen: set[str] = set()
    scenarios: dict[str, str] = {}
    normalized: list[tuple[Case, str]] = []
    for case in cases:
        if case.case_id in seen:
            raise ValueError(f"duplicate case ID: {case.case_id}")
        seen.add(case.case_id)
        previous = scenarios.setdefault(case.scenario_id, case.split)
        if previous != case.split:
            raise ValueError(f"scenario crosses splits: {case.scenario_id}")
        text = _normalized(case.text)
        for other, candidate in normalized:
            if other.split != case.split and (
                text == candidate or SequenceMatcher(None, text, candidate).ratio() >= 0.9
            ):
                raise ValueError(f"cross-split near duplicate: {other.case_id}, {case.case_id}")
        normalized.append((case, text))
