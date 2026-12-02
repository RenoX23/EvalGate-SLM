"""Bounded Groq HTTPS adapter; no redirects, retries, tools or reasoning logs."""

import http.client
import json
import math
import ssl
from time import monotonic, sleep

from evalgate.jsonio import parse_json
from evalgate.providers import Completion, ProviderError

PRICING = {
    "openai/gpt-oss-20b": (0.17, 0.36),
    "openai/gpt-oss-120b": (0.33, 0.71),
}
PRICE_DATE = "2026-12-02"
PRICE_SOURCE = "https://console.groq.com/docs/models"


def _post(key: str, payload: dict[str, object], timeout: float) -> tuple[object, dict[str, str]]:
    """Enforce a total I/O deadline and bounded response size on the official host."""
    deadline = monotonic() + timeout
    connection = http.client.HTTPSConnection(
        "api.groq.com", timeout=timeout, context=ssl.create_default_context()
    )
    try:
        connection.connect()
        sock = connection.sock
        if sock is None:
            raise ProviderError("transport_error")

        def remaining() -> float:
            seconds = deadline - monotonic()
            if seconds <= 0:
                raise TimeoutError()
            sock.settimeout(seconds)
            return seconds

        remaining()
        connection.request(
            "POST",
            "/openai/v1/chat/completions",
            body=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "User-Agent": "EvalGate-SLM/0.1",
            },
        )
        remaining()
        response = connection.getresponse()
        if response.status != 200:
            category = "rate_limit" if response.status == 429 else "provider_error"
            if response.status in (401, 403):
                category = "authentication_error"
            code = "unrecognized"
            if response.status == 400:
                error_chunks: list[bytes] = []
                error_size = 0
                while error_size <= 32768:
                    remaining()
                    chunk = response.read1(32769 - error_size)
                    if not chunk:
                        break
                    error_chunks.append(chunk)
                    error_size += len(chunk)
                try:
                    if error_size > 32768:
                        raise ValueError("error response exceeds diagnostic limit")
                    error_bytes = b"".join(error_chunks)
                    error_body = parse_json(error_bytes.decode("utf-8"))
                    if (
                        isinstance(error_body, dict)
                        and isinstance(error_body.get("error"), dict)
                        and error_body["error"].get("code") == "json_validate_failed"
                    ):
                        code = "json_validate_failed"
                except (ValueError, UnicodeError):
                    code = "unrecognized"
            metadata = {"http_status": response.status, "provider_code": code}
            if response.status == 400 and code == "json_validate_failed":
                raise ProviderError("invalid_output", metadata=metadata)
            raise ProviderError(category, stop_run=response.status < 500, metadata=metadata)
        headers = {
            name.lower(): value
            for name, value in response.getheaders()
            if name.lower().startswith("x-ratelimit-")
        }
        chunks: list[bytes] = []
        size = 0
        while True:
            remaining()
            chunk = response.read1(min(65536, 1_000_001 - size))
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if size > 1_000_000:
                raise ProviderError("provider_error")
        return parse_json(b"".join(chunks).decode("utf-8")), headers
    except TimeoutError:
        raise
    except (OSError, http.client.HTTPException) as exc:
        raise ProviderError("transport_error") from exc
    except (ValueError, UnicodeError) as exc:
        raise ProviderError("provider_error") from exc
    finally:
        connection.close()


class GroqProvider:
    """Serial inference with conservative reservation and explicit throttling."""

    def __init__(
        self,
        key: str,
        model: str,
        max_requests: int,
        max_cost_usd: float,
        interval_seconds: float = 2.1,
        max_completion_tokens: int = 512,
    ) -> None:
        if not key or any(character.isspace() for character in key):
            raise ValueError("invalid Groq credential configuration")
        if model not in PRICING:
            raise ValueError("unsupported model; verify model and pricing before use")
        if type(max_requests) is not int or not 1 <= max_requests <= 1000:
            raise ValueError("max_requests must be an integer from 1 to 1000")
        if (
            isinstance(max_cost_usd, bool)
            or not math.isfinite(max_cost_usd)
            or not 0 < max_cost_usd <= 5
        ):
            raise ValueError("max_cost_usd must be finite, positive and at most 5")
        if not math.isfinite(interval_seconds) or not 0 <= interval_seconds <= 60:
            raise ValueError("interval_seconds must be between 0 and 60")
        if type(max_completion_tokens) is not int or not 64 <= max_completion_tokens <= 2048:
            raise ValueError("max_completion_tokens must be between 64 and 2048")
        self._key = key
        self.model = model
        self.max_requests = max_requests
        self.max_cost_usd = max_cost_usd
        self.interval_seconds = interval_seconds
        self.max_completion_tokens = max_completion_tokens
        self.requests = 0
        self.reserved_usd = 0.0
        self._last_request: float | None = None
        self.rate_headers: dict[str, str] = {}

    def metadata(self) -> dict[str, object]:
        """Record effective request settings, limits and price assumptions, never the key."""
        input_price, output_price = PRICING[self.model]
        return {
            "kind": "groq",
            "model": self.model,
            "parameters": {
                "temperature": 0,
                "seed": 0,
                "reasoning_effort": "low",
                "include_reasoning": False,
                "response_format": {"type": "json_object"},
                "max_completion_tokens": self.max_completion_tokens,
                "stream": False,
            },
            "limits": {
                "max_requests": self.max_requests,
                "max_cost_usd": self.max_cost_usd,
                "interval_seconds": self.interval_seconds,
                "retries": 0,
            },
            "requests_attempted": self.requests,
            "conservative_reserved_usd": self.reserved_usd,
            "pricing": {
                "input_per_million_usd": input_price,
                "output_per_million_usd": output_price,
                "verified_date": PRICE_DATE,
                "source": PRICE_SOURCE,
                "basis": "uncached list-price estimate, not invoice or actual free-tier charge",
            },
            "last_rate_headers": dict(self.rate_headers),
        }

    def complete(self, case_id: str, system: str, user: str, timeout_seconds: float) -> Completion:
        """Reserve a worst-case byte/token estimate before a single bounded request."""
        attempt_start = monotonic()
        input_price, output_price = PRICING[self.model]
        # UTF-8 bytes exceed BPE token counts; 256 extra tokens cover chat framing.
        reserve = (
            (len(system.encode()) + len(user.encode()) + 256) * input_price
            + self.max_completion_tokens * output_price
        ) / 1_000_000
        if self.requests >= self.max_requests or self.reserved_usd + reserve > self.max_cost_usd:
            raise ProviderError(
                "budget_exceeded",
                stop_run=True,
                metadata={"attempted": False, "blocked_by": "budget_exceeded"},
            )
        if self._last_request is not None:
            wait = max(0, self.interval_seconds - (monotonic() - self._last_request))
            if wait >= timeout_seconds:
                raise TimeoutError()
            sleep(wait)
        self.requests += 1
        self.reserved_usd += reserve
        self._last_request = monotonic()
        parameters = self.metadata()["parameters"]
        if not isinstance(parameters, dict):
            raise ValueError("invalid provider parameters")
        payload: dict[str, object] = {
            "model": self.model,
            **parameters,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        started = monotonic()
        remaining_timeout = timeout_seconds - (monotonic() - attempt_start)
        if remaining_timeout <= 0:
            raise TimeoutError()
        try:
            body, self.rate_headers = _post(self._key, payload, remaining_timeout)
        except ProviderError as exc:
            exc.metadata = {**(exc.metadata or {}), "network_seconds": monotonic() - started}
            raise
        except TimeoutError as exc:
            raise ProviderError(
                "timeout", metadata={"network_seconds": monotonic() - started}
            ) from exc
        network_seconds = monotonic() - started
        try:
            if not isinstance(body, dict) or body.get("model") != self.model:
                raise ValueError("unexpected response model")
            choices = body["choices"]
            if not isinstance(choices, list) or len(choices) != 1:
                raise ValueError("unexpected choices")
            choice = choices[0]
            text = choice["message"]["content"]
            if not isinstance(text, str) or len(text) > 16_384:
                raise ValueError("invalid response text")
            usage = body.get("usage") or {}
            if not isinstance(usage, dict):
                raise ValueError("invalid usage")
            input_tokens = _token_count(usage.get("prompt_tokens"))
            output_tokens = _token_count(usage.get("completion_tokens"))
            metadata = {
                "actual_model": body["model"],
                "finish_reason": choice.get("finish_reason"),
                "system_fingerprint": body.get("system_fingerprint"),
                "request_id": body.get("id"),
                "network_seconds": network_seconds,
            }
            return Completion(text, input_tokens, output_tokens, metadata)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError("provider_error") from exc


def _token_count(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError("invalid usage count")
    return value
