"""One module per report table (§6.1 .. §6.19).

Each module exposes a `build_quarterly(...)` and/or `build_yearly(...)` that
returns a `TableData` (headers + rows) ready to be JSON-serialised for the
frontend or written to the Sheet via the diff engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TableData:
    key: str  # stable identifier used in the API and the sheet layout map
    title: str
    headers: list[str]
    rows: list[list[Any]]
    # Optional metadata: which columns the diff engine must NOT overwrite
    preserved_columns: list[str] = None  # type: ignore[assignment]

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "title": self.title,
            "headers": self.headers,
            "rows": self.rows,
            "preserved_columns": self.preserved_columns or [],
        }
