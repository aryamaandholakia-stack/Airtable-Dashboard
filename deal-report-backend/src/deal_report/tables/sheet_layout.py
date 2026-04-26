"""Maps each report-table key (§6.1 .. §6.19) to a tab name + cell range.

This file is a placeholder until step 2 of the rollout is completed: running
`scripts/inspect_sheet.py` to enumerate every tab and the first five rows,
then editing this file to fill in the real ranges. The diff engine is the only
consumer, and it will surface any unmapped table key clearly.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SheetTarget:
    tab: str
    # Anchor cell of the data block. The diff engine writes a rectangle starting here,
    # sized by len(rows) x len(headers). Headers are written above the anchor — see
    # `header_anchor` below if non-default.
    data_anchor_a1: str
    header_anchor_a1: str | None = None  # defaults to one row above data_anchor


# Filled in after step 2. Until then every entry is None and the diff engine
# raises a clear "unmapped" error per table.
SHEET_LAYOUT: dict[str, SheetTarget | None] = {
    "quarterly_breakdown": None,
    "yearly_breakdown": None,
    "funnel_snapshot_quarterly": None,
    "funnel_snapshot_yearly": None,
    "passing_reasons_quarterly": None,
    "passing_reasons_yearly": None,
    "investment_stage_quarterly": None,
    "investment_stage_yearly": None,
    "funnel_x_stage_quarterly": None,
    "funnel_x_stage_yearly": None,
    "source_breakdown_quarterly": None,
    "source_breakdown_yearly": None,
    "funnel_x_source_quarterly": None,
    "funnel_x_source_yearly": None,
    "geography_noteworthy_quarterly": None,
    "source_noteworthy_quarterly": None,
    "source_noteworthy_yearly": None,
    "re_engagements_quarterly": None,
    "beco_target_quarterly": None,
    "off_target_deals": None,
}


def col_letter(idx_zero_based: int) -> str:
    """Convert a 0-based column index to A1 letters: 0->A, 25->Z, 26->AA."""
    s = ""
    n = idx_zero_based
    while True:
        n, r = divmod(n, 26)
        s = chr(65 + r) + s
        if n == 0:
            break
        n -= 1
    return s


def a1_offset(anchor: str, row_off: int, col_off: int) -> str:
    """anchor like 'B5', return cell offset by (rows, cols)."""
    col = ""
    row = ""
    for ch in anchor:
        if ch.isalpha():
            col += ch
        else:
            row += ch
    col_idx = 0
    for ch in col:
        col_idx = col_idx * 26 + (ord(ch.upper()) - 64)
    col_idx -= 1
    return f"{col_letter(col_idx + col_off)}{int(row) + row_off}"


def a1_rect(anchor: str, n_rows: int, n_cols: int) -> str:
    end = a1_offset(anchor, n_rows - 1, n_cols - 1)
    return f"{anchor}:{end}"
