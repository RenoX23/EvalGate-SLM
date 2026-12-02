"""Reproducible fixture baseline measurements, without model or cost claims."""

import hashlib
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from evalgate.baseline import predict
from evalgate.dataset import SPLITS, Case, load_cases
from evalgate.task import TASK_VERSION


def _metrics(cases: list[Case]) -> dict[str, object]:
    predictions = [predict(case.text) for case in cases]
    count = len(cases)
    intent = sum(p.intent == c.expected.intent for p, c in zip(predictions, cases, strict=True))
    reference = sum(
        p.order_id == c.expected.order_id for p, c in zip(predictions, cases, strict=True)
    )
    joint = sum(p == c.expected for p, c in zip(predictions, cases, strict=True))
    return {
        "count": count,
        "scenario_groups": len({case.scenario_id for case in cases}),
        "intent_correct": intent,
        "order_id_correct": reference,
        "joint_correct": joint,
        "intent_accuracy": intent / count if count else None,
        "order_id_accuracy": reference / count if count else None,
        "joint_accuracy": joint / count if count else None,
    }


def baseline_report(path: Path) -> dict[str, object]:
    """Score every fixture and record identities and denominators for reproduction."""
    cases = load_cases(path)
    missing = set(SPLITS) - {case.split for case in cases}
    if missing:
        raise ValueError(f"missing required splits: {', '.join(sorted(missing))}")
    return {
        "task_version": TASK_VERSION,
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "baseline": "keyword-v1",
        "baseline_source_sha256": hashlib.sha256(
            Path(__file__).with_name("baseline.py").read_bytes()
        ).hexdigest(),
        "data_kind": "unknown",
        "splits": {
            split: {
                "overall": _metrics([case for case in cases if case.split == split]),
                "by_slice": {
                    name: _metrics([c for c in cases if c.split == split and c.slice == name])
                    for name in sorted({c.slice for c in cases if c.split == split})
                },
                "by_intent": {
                    name: _metrics(
                        [c for c in cases if c.split == split and c.expected.intent == name]
                    )
                    for name in sorted({c.expected.intent for c in cases if c.split == split})
                },
            }
            for split in SPLITS
        },
        "label_counts": dict(sorted(Counter(c.expected.intent for c in cases).items())),
        "cases": [
            {
                "case_id": case.case_id,
                "split": case.split,
                "scenario_id": case.scenario_id,
                "expected": asdict(case.expected),
                "predicted": asdict(predict(case.text)),
            }
            for case in cases
        ],
    }
