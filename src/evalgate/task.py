"""Versioned support-triage output contract."""

import re
from dataclasses import dataclass
from typing import Literal, cast

Intent = Literal["refund", "delivery", "cancel", "account", "other", "needs_review"]
INTENTS = ("refund", "delivery", "cancel", "account", "other", "needs_review")
TASK_VERSION = "support-triage-v1"
ORDER_ID = re.compile(r"ORD-[0-9]{6}", re.ASCII)


@dataclass(frozen=True)
class Prediction:
    """Only explicit order references may be returned; uncertainty uses needs_review."""

    intent: Intent
    order_id: str | None

    @classmethod
    def from_dict(cls, value: object) -> "Prediction":
        """Reject missing, extra, or incorrectly typed output fields."""
        if not isinstance(value, dict) or set(value) != {"intent", "order_id"}:
            raise ValueError("prediction requires exactly intent and order_id")
        intent = value["intent"]
        order_id = value["order_id"]
        if not isinstance(intent, str) or intent not in INTENTS:
            raise ValueError("invalid intent")
        if order_id is not None and (
            not isinstance(order_id, str) or ORDER_ID.fullmatch(order_id) is None
        ):
            raise ValueError("invalid order_id")
        return cls(cast(Intent, intent), order_id)
