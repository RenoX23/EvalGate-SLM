"""Exercise task boundaries independently of dataset generation."""

import pytest

from evalgate.baseline import predict
from evalgate.task import Prediction


@pytest.mark.parametrize(
    "value",
    [
        {},
        {"intent": "refund", "order_id": None, "extra": True},
        {"intent": "bogus", "order_id": None},
        {"intent": True, "order_id": None},
        {"intent": "refund", "order_id": 123456},
        {"intent": "refund", "order_id": "ord-123456"},
        {"intent": "refund", "order_id": "ORD-１２３４５６"},
    ],
)
def test_invalid_predictions_rejected(value: object) -> None:
    with pytest.raises(ValueError):
        Prediction.from_dict(value)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", Prediction("needs_review", None)),
        ("refund ord-123456", Prediction("refund", "ORD-123456")),
        ("refund ORD-123456 ORD-123456", Prediction("refund", "ORD-123456")),
        ("refund ORD-123456 ORD-654321", Prediction("needs_review", None)),
        ("refund XORD-1234567", Prediction("refund", None)),
        ("cancel and refund", Prediction("needs_review", None)),
        ("hello there", Prediction("other", None)),
    ],
)
def test_rules_boundaries(text: str, expected: Prediction) -> None:
    assert predict(text) == expected


def test_baseline_known_negation_limitation() -> None:
    # Preserve the documented simple baseline rather than tuning to held-out labels.
    assert predict("I do not want a refund; send a receipt").intent == "refund"
