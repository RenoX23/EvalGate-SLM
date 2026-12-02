"""Frozen keyword baseline; deliberately simple and not a security boundary."""

import re

from evalgate.task import Intent, Prediction

RULES: tuple[tuple[Intent, str], ...] = (
    ("refund", r"\b(refund|reimbursement|money back)\b"),
    ("delivery", r"\b(delivery|tracking|shipment|parcel|arrive)\b"),
    ("cancel", r"\b(cancel|cancellation)\b"),
    ("account", r"\b(password|login|log in|sign in|locked out)\b"),
)


def predict(text: str) -> Prediction:
    """Match intent keywords and extract one distinct explicit order reference."""
    matches = [intent for intent, pattern in RULES if re.search(pattern, text, re.IGNORECASE)]
    intent: Intent = matches[0] if len(matches) == 1 else "needs_review"
    if not matches and text.strip():
        intent = "other"
    references = set(re.findall(r"\bORD-[0-9]{6}\b", text, re.IGNORECASE))
    normalized = {reference.upper() for reference in references}
    order_id = next(iter(normalized)) if len(normalized) == 1 else None
    if len(normalized) > 1:
        intent = "needs_review"
    return Prediction(intent, order_id)
