"""Diff engine: BECO Target preservation + idempotency."""

from __future__ import annotations

from typing import Any

from deal_report.diff import diff_table, write_diff
from deal_report.tables import TableData
from deal_report.tables.sheet_layout import SHEET_LAYOUT, SheetTarget


class FakeSheets:
    """In-memory stand-in for SheetsClient."""

    def __init__(self) -> None:
        # tab -> {a1 -> value}
        self.cells: dict[str, dict[str, Any]] = {}
        self.writes: list[tuple[str, str, list[list[Any]]]] = []

    def _grid(self, tab: str, anchor: str, n_rows: int, n_cols: int) -> list[list[Any]]:
        from deal_report.tables.sheet_layout import a1_offset

        out = [[None] * n_cols for _ in range(n_rows)]
        tab_cells = self.cells.get(tab, {})
        for r in range(n_rows):
            for c in range(n_cols):
                a1 = a1_offset(anchor, r, c)
                if a1 in tab_cells:
                    out[r][c] = tab_cells[a1]
        return out

    def read_range(self, tab: str, a1_range: str) -> list[list[Any]]:
        anchor, end = a1_range.split(":")
        # Read all cells from the rectangle [anchor, end]; we shortcut by computing dims

        # Walk: find the bottom-right relative offsets
        # Easy way: we know callers pass anchor:offset, parse via a column-letters routine
        def parse(a1: str) -> tuple[int, int]:
            col = "".join(ch for ch in a1 if ch.isalpha())
            row = int("".join(ch for ch in a1 if ch.isdigit()))
            col_idx = 0
            for ch in col:
                col_idx = col_idx * 26 + (ord(ch.upper()) - 64)
            return row - 1, col_idx - 1

        ar, ac = parse(anchor)
        er, ec = parse(end)
        n_rows = er - ar + 1
        n_cols = ec - ac + 1
        return self._grid(tab, anchor, n_rows, n_cols)

    def write_range(self, tab: str, a1_range: str, values: list[list[Any]]) -> None:
        from deal_report.tables.sheet_layout import a1_offset

        anchor = a1_range.split(":")[0]
        for r, row in enumerate(values):
            for c, v in enumerate(row):
                self.cells.setdefault(tab, {})[a1_offset(anchor, r, c)] = v

    def batch_write(self, writes: list[tuple[str, str, list[list[Any]]]]) -> list[dict]:
        for tab, rng, values in writes:
            self.writes.append((tab, rng, values))
            self.write_range(tab, rng, values)
        return [{"tab": t, "range": r, "ok": True} for t, r, _ in writes]


def _install_layout(key: str, target: SheetTarget) -> None:
    SHEET_LAYOUT[key] = target


def _uninstall(key: str) -> None:
    SHEET_LAYOUT[key] = None


def test_diff_changes_only_show_differences():
    key = "test_table_1"
    _install_layout(key, SheetTarget(tab="T1", data_anchor_a1="A2"))
    try:
        sheets = FakeSheets()
        # Pre-populate sheet with all-None
        td = TableData(
            key=key,
            title="t",
            headers=["A", "B", "C"],
            rows=[[1, 2, 3], [4, 5, 6]],
        )
        d = diff_table(sheets, td)  # type: ignore[arg-type]
        assert d is not None
        # Every cell differs from None
        assert d.changed == 6
    finally:
        _uninstall(key)


def test_idempotency_after_write():
    key = "test_table_2"
    _install_layout(key, SheetTarget(tab="T2", data_anchor_a1="A2"))
    try:
        sheets = FakeSheets()
        td = TableData(
            key=key,
            title="t",
            headers=["A", "B"],
            rows=[[10, 20], [30, 40]],
        )
        from deal_report.diff import diff_all

        summary = diff_all(sheets, {key: td})  # type: ignore[arg-type]
        write_diff(sheets, summary, {key: td})  # type: ignore[arg-type]
        # Second pass: no diff
        summary2 = diff_all(sheets, {key: td})  # type: ignore[arg-type]
        assert summary2.total_changed == 0
    finally:
        _uninstall(key)


def test_beco_target_column_is_preserved():
    """Push twice; the BECO Target column must be byte-identical before and after."""
    key = "beco_target_quarterly"
    target = SheetTarget(tab="BECO", data_anchor_a1="A2")
    _install_layout(key, target)
    try:
        sheets = FakeSheets()
        # Pre-populate the BECO Target column (column index 2) with manually entered values.
        from deal_report.tables.sheet_layout import a1_offset

        sheets.cells.setdefault("BECO", {})[a1_offset("A2", 0, 2)] = 5_000_000
        sheets.cells["BECO"][a1_offset("A2", 1, 2)] = 8_000_000

        td = TableData(
            key=key,
            title="BECO Target vs Actual",
            headers=["Quarter", "Deal Stage", "BECO Target", "UAE", "KSA"],
            rows=[
                ["2026-Q1", "Pre-Seed", None, 3, 1],
                ["2026-Q1", "Seed", None, 5, 2],
            ],
            preserved_columns=["BECO Target"],
        )

        from deal_report.diff import diff_all

        summary = diff_all(sheets, {key: td})  # type: ignore[arg-type]
        write_diff(sheets, summary, {key: td})  # type: ignore[arg-type]

        # Read back BECO Target column — must be unchanged.
        assert sheets.cells["BECO"][a1_offset("A2", 0, 2)] == 5_000_000
        assert sheets.cells["BECO"][a1_offset("A2", 1, 2)] == 8_000_000

        # Second push — must be empty diff.
        summary2 = diff_all(sheets, {key: td})  # type: ignore[arg-type]
        assert summary2.total_changed == 0
        # And BECO Target STILL unchanged.
        assert sheets.cells["BECO"][a1_offset("A2", 0, 2)] == 5_000_000
        assert sheets.cells["BECO"][a1_offset("A2", 1, 2)] == 8_000_000
    finally:
        _uninstall(key)


def test_unmapped_table_surfaced_not_silently_dropped():
    from deal_report.diff import diff_all

    sheets = FakeSheets()
    td = TableData(key="not_in_layout", title="x", headers=["A"], rows=[[1]])
    s = diff_all(sheets, {"not_in_layout": td})  # type: ignore[arg-type]
    assert s.unmapped == ["not_in_layout"]
    assert s.diffs == []
