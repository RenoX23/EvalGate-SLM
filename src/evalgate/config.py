"""Load only the required credential; local env files are never executed."""

import os
from pathlib import Path


def groq_api_key(env_file: Path = Path(".env")) -> str:
    """Prefer the process environment; support a single literal local assignment."""
    key = os.environ.get("GROQ_API_KEY")
    if key is None and env_file.exists():
        values: list[str] = []
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.partition("=")
            if separator and name.strip() == "GROQ_API_KEY":
                values.append(value.strip())
        if len(values) > 1:
            raise ValueError("duplicate GROQ_API_KEY assignments")
        key = values[0] if values else None
        if key and key[0] in ("'", '"'):
            if len(key) < 2 or key[-1] != key[0]:
                raise ValueError("GROQ_API_KEY has unmatched quotes")
            key = key[1:-1]
    if not key or not key.isascii() or any(character.isspace() for character in key):
        raise ValueError("configure GROQ_API_KEY in the environment or local .env")
    return key
