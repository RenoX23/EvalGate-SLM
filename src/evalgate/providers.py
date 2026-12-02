"""Provider protocol and offline adapters. Neither receives expected labels."""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from evalgate.baseline import predict
from evalgate.jsonio import read_json

ERRORS = (
    "timeout",
    "rate_limit",
    "transport_error",
    "provider_error",
    "authentication_error",
    "budget_exceeded",
    "invalid_output",
)


class ProviderError(Exception):
    """A sanitized provider failure category suitable for artifacts."""

    def __init__(
        self, category: str, stop_run: bool = False, metadata: dict[str, object] | None = None
    ) -> None:
        if category not in ERRORS:
            raise ValueError("unknown provider failure category")
        self.category = category
        self.stop_run = stop_run
        self.metadata = metadata
        super().__init__(category)


@dataclass(frozen=True)
class Completion:
    """Raw output and usage; unknown usage stays null, never zero by assumption."""

    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    response_metadata: dict[str, object] | None = None


class Provider(Protocol):
    """Adapters must enforce timeouts themselves; no unsafe thread cancellation."""

    def metadata(self) -> dict[str, object]: ...

    def complete(
        self, case_id: str, system: str, user: str, timeout_seconds: float
    ) -> Completion: ...


class RulesProvider:
    """Wrap the frozen baseline; the system prompt does not affect these rules."""

    def metadata(self) -> dict[str, object]:
        """Identify implementation and effective parameters."""
        return {
            "kind": "rules",
            "model": "keyword-v1",
            "parameters": {},
            "implementation_sha256": hashlib.sha256(
                Path(__file__).with_name("baseline.py").read_bytes()
            ).hexdigest(),
        }

    def complete(self, case_id: str, system: str, user: str, timeout_seconds: float) -> Completion:
        """Apply rules locally without token billing or model generation."""
        return Completion(json.dumps(asdict(predict(user))))


class ReplayProvider:
    """Replay explicit offline responses; these are not new model inference."""

    def __init__(self, path: Path, expected_ids: set[str]) -> None:
        value = read_json(path)
        if not isinstance(value, dict) or set(value) != expected_ids:
            raise ValueError("replay case IDs must exactly match the selected dataset split")
        self.responses: dict[str, Completion | str] = {}
        for case_id, response in value.items():
            if not isinstance(response, dict) or set(response) != {"text", "error"}:
                raise ValueError("replay response needs exactly text and error")
            text, error = response["text"], response["error"]
            if error is not None:
                if not isinstance(error, str) or error not in ERRORS or text is not None:
                    raise ValueError("invalid replay failure")
                self.responses[case_id] = error
            elif not isinstance(text, str) or len(text) > 16_384:
                raise ValueError("invalid replay output")
            else:
                self.responses[case_id] = Completion(text)
        self.sha256 = hashlib.sha256(path.read_bytes()).hexdigest()

    def metadata(self) -> dict[str, object]:
        """Make replay identity explicit so timing is not mistaken for model latency."""
        return {
            "kind": "replay",
            "model": "offline-replay",
            "parameters": {},
            "responses_sha256": self.sha256,
        }

    def complete(self, case_id: str, system: str, user: str, timeout_seconds: float) -> Completion:
        """Return one saved outcome or a sanitized simulated failure."""
        response = self.responses[case_id]
        if isinstance(response, str):
            raise ProviderError(response)
        return response
