"""Parameter-bound DuckDB persistence with serialized access and bounded retention."""

import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb


class Store:
    def __init__(self, path: Path | str = ":memory:") -> None:
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = duckdb.connect(str(path))
        self.lock = threading.Lock()
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS ledger (id VARCHAR PRIMARY KEY, created_at VARCHAR, payload VARCHAR)"
        )

    def save(self, identifier: str, payload: dict[str, Any]) -> None:
        with self.lock:
            self.connection.execute(
                "INSERT OR REPLACE INTO ledger VALUES (?, ?, ?)",
                [identifier, datetime.now(UTC).isoformat(), json.dumps(payload)],
            )
            self.connection.execute(
                "DELETE FROM ledger WHERE id NOT IN (SELECT id FROM ledger ORDER BY created_at DESC LIMIT 200)"
            )

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.lock:
            rows = self.connection.execute(
                "SELECT payload FROM ledger ORDER BY created_at DESC LIMIT ?",
                [min(max(limit, 1), 200)],
            ).fetchall()
        return [json.loads(r[0]) for r in rows]

    def close(self) -> None:
        self.connection.close()
