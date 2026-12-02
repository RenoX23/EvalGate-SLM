"""Transactional reservations shared by every local playground request."""

import math
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path


class LiveBudget:
    """Reserve before dispatch and retain reservations even if a request fails."""

    def __init__(self, path: Path, requests_per_day: int = 25, usd_per_day: float = 0.05) -> None:
        self.path = path
        self.requests_per_day = requests_per_day
        self.usd_per_day = usd_per_day
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS budget "
                "(day TEXT PRIMARY KEY, requests INTEGER NOT NULL, reserved REAL NOT NULL)"
            )

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Use a short transaction and a bounded lock wait."""
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def status(self) -> dict[str, int | float]:
        """Return counts, not credentials or request bodies."""
        day = datetime.now(UTC).date().isoformat()
        with self.connect() as connection:
            row = connection.execute(
                "SELECT requests, reserved FROM budget WHERE day = ?", (day,)
            ).fetchone()
        count, reserved = row if row else (0, 0.0)
        return {
            "requests_used": count,
            "requests_limit": self.requests_per_day,
            "reserved_usd": reserved,
            "reservation_limit_usd": self.usd_per_day,
        }

    def reserve(self, estimate: float) -> bool:
        """Serialize competing reservations; never refund an uncertain failed dispatch."""
        if not math.isfinite(estimate) or estimate <= 0:
            raise ValueError("reservation must be finite and positive")
        day = datetime.now(UTC).date().isoformat()
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT requests, reserved FROM budget WHERE day = ?", (day,)
            ).fetchone()
            count, reserved = row if row else (0, 0.0)
            if count >= self.requests_per_day or reserved + estimate > self.usd_per_day:
                return False
            connection.execute(
                "INSERT INTO budget(day, requests, reserved) VALUES (?, ?, ?) "
                "ON CONFLICT(day) DO UPDATE SET requests=excluded.requests, "
                "reserved=excluded.reserved",
                (day, count + 1, reserved + estimate),
            )
        return True
