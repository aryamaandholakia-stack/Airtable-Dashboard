"""§6.2 Yearly Breakdown of Number of Deals."""

from __future__ import annotations

from ..metrics import deals_in_year, pct_change
from ..models import Deal
from . import TableData

HEADERS = [
    "Year",
    "Number of Deals",
    "YoY Change",
    "Number of Noteworthy",
    "Noteworthy %",
    "YoY Change",
]


def build(deals: list[Deal], years: list[int]) -> TableData:
    counts: dict[int, int] = {}
    note_counts: dict[int, int] = {}
    for y in years:
        in_y = deals_in_year(deals, y)
        counts[y] = len(in_y)
        note_counts[y] = sum(1 for d in in_y if d.noteworthy)
    rows: list[list] = []
    for y in years:
        n = counts[y]
        nw = note_counts[y]
        rows.append(
            [
                y,
                n,
                pct_change(n, counts.get(y - 1)),
                nw,
                (nw / n) if n else None,
                pct_change(nw, note_counts.get(y - 1)),
            ]
        )
    return TableData(key="yearly_breakdown", title="Yearly Breakdown of Number of Deals",
                    headers=HEADERS, rows=rows)
