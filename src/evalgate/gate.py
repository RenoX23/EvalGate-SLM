"""Paired release checks recomputed from saved raw outcomes."""

import hashlib
import random
from dataclasses import asdict, dataclass
from pathlib import Path

from evalgate.runs import finite_number, load_run
from evalgate.scoring import score, summarize


@dataclass(frozen=True)
class Policy:
    """Point-estimate thresholds, not statistical or production-safety guarantees."""

    min_joint: float = 0.90
    min_schema: float = 0.99
    max_drop: float = 0.0
    min_cases: int = 200
    min_groups: int = 50

    def validate(self) -> None:
        """Prevent NaN or malformed configuration from bypassing comparisons."""
        for name in ("min_joint", "min_schema", "max_drop"):
            finite_number(getattr(self, name), name, 0, 1)
        for name in ("min_cases", "min_groups"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")


def compare(dataset: Path, baseline: Path, candidate: Path, policy: Policy) -> dict[str, object]:
    """Require identical cases, score both runs and emit an explainable gate verdict."""
    policy.validate()
    old, cases = load_run(baseline, dataset)
    new, other_cases = load_run(candidate, dataset)
    if old.split != new.split or [c.case_id for c in cases] != [c.case_id for c in other_cases]:
        raise ValueError("baseline and candidate must select identical cases")
    if old.split != "test":
        raise ValueError("release gates require the held-out test split")
    old_outcomes, new_outcomes = old.outcome_map(), new.outcome_map()
    old_metrics, new_metrics = summarize(cases, old_outcomes), summarize(cases, new_outcomes)
    old_attempted = sum(
        not (item.response_metadata and item.response_metadata.get("attempted") is False)
        for item in old.outcomes
    )
    new_attempted = sum(
        not (item.response_metadata and item.response_metadata.get("attempted") is False)
        for item in new.outcomes
    )
    reasons: list[str] = []
    group_count = len({case.scenario_id for case in cases})
    if len(cases) < policy.min_cases:
        reasons.append(f"insufficient test cases: {len(cases)} < {policy.min_cases}")
    if group_count < policy.min_groups:
        reasons.append(f"insufficient scenario groups: {group_count} < {policy.min_groups}")
    for field, floor in (("joint_correct", policy.min_joint), ("schema_valid", policy.min_schema)):
        old_value = finite_number(old_metrics[field], field, 0, 1)
        new_value = finite_number(new_metrics[field], field, 0, 1)
        if new_attempted == len(cases) and new_value < floor:
            reasons.append(f"{field}: candidate {new_value:.6f} below floor {floor:.6f}")
        if (
            old_attempted == new_attempted == len(cases)
            and old_value - new_value > policy.max_drop + 1e-12
        ):
            reasons.append(f"{field}: regression exceeds allowed drop {policy.max_drop:.6f}")
    if any(
        item.error is not None and item.error != "invalid_output"
        for item in old.outcomes + new.outcomes
    ):
        reasons.append("provider failures make release evidence incomplete")
    groups: dict[str, list[int]] = {}
    for case in cases:
        delta = int(score(case, *new_outcomes[case.case_id]).joint_correct) - int(
            score(case, *old_outcomes[case.case_id]).joint_correct
        )
        groups.setdefault(case.scenario_id, []).append(delta)
    clusters = list(groups.values())
    incomplete = any(
        item.response_metadata and item.response_metadata.get("attempted") is False
        for item in old.outcomes + new.outcomes
    )
    if incomplete:
        reasons.append("unattempted cases: paired quality and interval are unavailable")
    rng = random.Random(0)
    samples: list[float] = []
    for _ in range(0 if incomplete else 2000):
        sample = [rng.choice(clusters) for _ in clusters]
        samples.append(sum(sum(group) for group in sample) / sum(len(group) for group in sample))
    samples.sort()
    if old_attempted != len(cases):
        old_metrics = {
            "status": "incomplete",
            "planned_count": len(cases),
            "attempted_count": old_attempted,
        }
    if new_attempted != len(cases):
        new_metrics = {
            "status": "incomplete",
            "planned_count": len(cases),
            "attempted_count": new_attempted,
        }
    return {
        "gate_version": 1,
        "scorer_sha256": hashlib.sha256(
            Path(__file__).with_name("scoring.py").read_bytes()
        ).hexdigest(),
        "passed": not reasons,
        "dataset_sha256": old.dataset_sha256,
        "run_identity": {
            "baseline": {
                "provider": old.provider,
                "prompt_version": old.prompt.version,
                "prompt_sha256": old.prompt.sha256,
            },
            "candidate": {
                "provider": new.provider,
                "prompt_version": new.prompt.version,
                "prompt_sha256": new.prompt.sha256,
            },
        },
        "contains_replay": "replay" in (old.provider["kind"], new.provider["kind"]),
        "reasons": reasons,
        "baseline": old_metrics,
        "candidate": new_metrics,
        "policy": asdict(policy),
        "policy_relaxed": policy.min_joint < 0.90
        or policy.min_schema < 0.99
        or policy.max_drop > 0
        or policy.min_cases < 200
        or policy.min_groups < 50,
        "paired_joint_delta": None
        if incomplete
        else sum(sum(group) for group in clusters) / len(cases),
        "group_bootstrap_95_interval": None if incomplete else [samples[49], samples[1949]],
        "bootstrap": {"seed": 0, "iterations": 0 if incomplete else 2000, "groups": len(clusters)},
        "uncertainty_note": "Descriptive grouped bootstrap; gate uses point thresholds. "
        "Synthetic scenarios do not establish production safety.",
    }
