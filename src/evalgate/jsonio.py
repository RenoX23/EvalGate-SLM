"""Strict bounded JSON input for evaluation artifacts."""

import json
import math
from pathlib import Path


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value: str) -> object:
    raise ValueError(f"non-finite JSON number: {value}")


def _float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("JSON number exceeds finite range")
    return number


def parse_json(text: str) -> object:
    """Reject duplicate keys, NaN, infinity and excessively nested JSON."""
    try:
        return json.loads(
            text, object_pairs_hook=_object, parse_constant=_constant, parse_float=_float
        )
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds parser limit") from exc


def read_json(path: Path, max_bytes: int = 20_000_000) -> object:
    """Bound artifact reads before decoding."""
    with path.open("rb") as source:
        content = source.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise ValueError("JSON artifact exceeds size limit")
    return parse_json(content.decode("utf-8"))
