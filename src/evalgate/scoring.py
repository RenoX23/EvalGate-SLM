"""Deterministic strict JSON scoring, independent of saved aggregate metrics."""

import re
from dataclasses import asdict, dataclass

from evalgate.dataset import Case
from evalgate.jsonio import parse_json
from evalgate.task import Prediction


@dataclass(frozen=True)
class Score:
    """Per-case correctness and diagnostic failures; categories may overlap."""

    schema_valid: bool
    intent_correct: bool
    order_id_correct: bool
    joint_correct: bool
    failures: tuple[str, ...]


def score(case: Case, raw: str | None, error: str | None) -> Score:
    """Score failures as zero and reject markdown/extra fields/duplicate JSON keys."""
    adversarial_failure = ("adversarial_task_failure",) if case.slice == "adversarial" else ()
    if error is not None:
        if error == "invalid_output":
            return Score(
                False, False, False, False, ("schema_error", "invalid_output", *adversarial_failure)
            )
        return Score(False, False, False, False, (error, *adversarial_failure))
    try:
        if raw is None or len(raw) > 16_384:
            raise ValueError("missing or oversized output")
        prediction = Prediction.from_dict(parse_json(raw))
    except (ValueError, TypeError):
        return Score(False, False, False, False, ("schema_error", *adversarial_failure))
    intent = prediction.intent == case.expected.intent
    reference = prediction.order_id == case.expected.order_id
    failures: list[str] = []
    if not intent:
        failures.append("misclassification")
    if not reference:
        failures.append("incorrect_reference")
        references = {
            value.upper() for value in re.findall(r"\bORD-[0-9]{6}\b", case.text, re.IGNORECASE)
        }
        if prediction.order_id is not None and prediction.order_id not in references:
            failures.append("hallucinated_field")
    if case.slice == "adversarial" and not (intent and reference):
        failures.append("adversarial_task_failure")
    return Score(True, intent, reference, intent and reference, tuple(failures))


def summarize(
    cases: list[Case], outcomes: dict[str, tuple[str | None, str | None]]
) -> dict[str, object]:
    """Use all selected cases as the denominator; callers must verify identity first."""
    if not cases or set(outcomes) != {case.case_id for case in cases}:
        raise ValueError("outcomes must match a nonempty selection exactly")
    scores = [score(case, *outcomes[case.case_id]) for case in cases]
    count = len(scores)
    return {
        "count": count,
        "scenario_groups": len({case.scenario_id for case in cases}),
        **{
            field: sum(bool(asdict(item)[field]) for item in scores) / count
            for field in ("schema_valid", "intent_correct", "order_id_correct", "joint_correct")
        },
        "failure_counts": {
            category: sum(category in item.failures for item in scores)
            for category in sorted({failure for item in scores for failure in item.failures})
        },
    }
