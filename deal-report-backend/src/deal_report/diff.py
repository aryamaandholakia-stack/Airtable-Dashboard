"""Diff engine: compare computed table data against existing sheet contents,
preserving manually maintained columns (e.g. BECO Target).

The key invariant the test suite locks in: pushing the same payload twice
produces an empty diff (idempotency), and the BECO Target column is byte
identical before and after a push.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .sheets_client import SheetsClient
from .tables import TableData
from .tables.sheet_layout import SHEET_LAYOUT, SheetTarget, a1_offset, a1_rect


@dataclass
class CellDiff:
    tab: str
    a1: str
    old: Any
    new: Any
    preserved: bool = False


@dataclass
class TableDiff:
    table_key: str
    tab: str
    range_a1: str
    cells: list[CellDiff]

    @property
    def changed(self) -> int:
        return sum(1 for c in self.cells if not c.preserved and c.old != c.new)

    @property
    def preserved_count(self) -> int:
        return sum(1 for c in self.cells if c.preserved)


@dataclass
class DiffSummary:
    diffs: list[TableDiff]
    unmapped: list[str]  # table keys with no SHEET_LAYOUT entry

    @property
    def total_changed(self) -> int:
        return sum(d.changed for d in self.diffs)

    @property
    def total_preserved(self) -> int:
        return sum(d.preserved_count for d in self.diffs)


def _normalise(v: Any) -> Any:
    """Sheets returns "" for empty cells; the orchestrator returns None.
    Treat them as equivalent so empty == None doesn't show as a diff."""
    if v is None:
        return ""
    if isinstance(v, float):
        # Round to 6 places to avoid trivial float drift in idempotency check.
        return round(v, 6)
    return v


def _sheet_value_to_write(v: Any) -> Any:
    """Convert None to "" for write payloads; everything else passes through."""
    return "" if v is None else v


def _read_existing(
    sheets: SheetsClient, target: SheetTarget, n_rows: int, n_cols: int
) -> list[list[Any]]:
    rng = a1_rect(target.data_anchor_a1, n_rows, n_cols)
    raw = sheets.read_range(target.tab, rng)
    # Normalise into a rectangle of the right size.
    grid = [[None] * n_cols for _ in range(n_rows)]
    for r, row in enumerate(raw):
        if r >= n_rows:
            break
        for c, cell in enumerate(row):
            if c >= n_cols:
                break
            grid[r][c] = cell
    return grid


def diff_table(sheets: SheetsClient, table: TableData) -> TableDiff | None:
    target = SHEET_LAYOUT.get(table.key)
    if target is None:
        return None
    n_rows = len(table.rows)
    n_cols = len(table.headers)
    if n_rows == 0:
        return TableDiff(table_key=table.key, tab="-", range_a1="-", cells=[])
    existing = _read_existing(sheets, target, n_rows, n_cols)

    preserved_set = set(table.preserved_columns or [])
    preserved_col_idx = {i for i, h in enumerate(table.headers) if h in preserved_set}

    cells: list[CellDiff] = []
    for r in range(n_rows):
        for c in range(n_cols):
            old = existing[r][c]
            new = table.rows[r][c]
            preserved = c in preserved_col_idx
            if preserved:
                # We never write preserved columns, but record them so the modal can
                # show "X cells preserved".
                cells.append(
                    CellDiff(
                        tab=target.tab,
                        a1=a1_offset(target.data_anchor_a1, r, c),
                        old=old,
                        new=old,  # we'd write old back as a no-op
                        preserved=True,
                    )
                )
                continue
            if _normalise(old) == _normalise(new):
                continue
            cells.append(
                CellDiff(
                    tab=target.tab,
                    a1=a1_offset(target.data_anchor_a1, r, c),
                    old=old,
                    new=new,
                )
            )
    return TableDiff(
        table_key=table.key,
        tab=target.tab,
        range_a1=a1_rect(target.data_anchor_a1, n_rows, n_cols),
        cells=cells,
    )


def diff_all(sheets: SheetsClient, tables: dict[str, TableData]) -> DiffSummary:
    diffs: list[TableDiff] = []
    unmapped: list[str] = []
    for key, td in tables.items():
        if SHEET_LAYOUT.get(key) is None:
            unmapped.append(key)
            continue
        result = diff_table(sheets, td)
        if result is not None:
            diffs.append(result)
    return DiffSummary(diffs=diffs, unmapped=unmapped)


def write_diff(sheets: SheetsClient, summary: DiffSummary, tables: dict[str, TableData]) -> list[dict]:
    """For each table with changes, write the full rectangle (preserved cells get
    their old value written back, which is a no-op on the sheet).
    Returns a list of per-write results — successful writes and failures both
    appear so the caller can report partial outcomes."""
    writes: list[tuple[str, str, list[list[Any]]]] = []
    for d in summary.diffs:
        if d.changed == 0:
            continue
        table = tables[d.table_key]
        # Reconstruct the rectangle: preserved columns keep their old value, others write new.
        target = SHEET_LAYOUT[d.table_key]
        assert target is not None
        n_rows = len(table.rows)
        n_cols = len(table.headers)
        existing = _read_existing(sheets, target, n_rows, n_cols)
        preserved_col_idx = {i for i, h in enumerate(table.headers) if h in (table.preserved_columns or [])}
        rect: list[list[Any]] = []
        for r in range(n_rows):
            row: list[Any] = []
            for c in range(n_cols):
                if c in preserved_col_idx:
                    row.append(_sheet_value_to_write(existing[r][c]))
                else:
                    row.append(_sheet_value_to_write(table.rows[r][c]))
            rect.append(row)
        writes.append((target.tab, d.range_a1, rect))
    return sheets.batch_write(writes)
