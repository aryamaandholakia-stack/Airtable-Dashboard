"""§6.1 Quarterly Breakdown of Number of Deals."""

from __future__ import annotations

from ..metrics import deals_in_quarter, pct_change
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = [
    "Quarter",
    "Number of Deals",
    "QoQ Change",
    "YoY Change",
    "Number of Noteworthy",
    "Noteworthy %",
    "QoQ Change",
    "YoY Change",
]


def build(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    counts: dict[str, int] = {}
    note_counts: dict[str, int] = {}
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        counts[q.label] = len(in_q)
        note_counts[q.label] = sum(1 for d in in_q if d.noteworthy)

    rows: list[list] = []
    for q in quarters:
        n = counts[q.label]
        nw = note_counts[q.label]
        prev_label = q.previous().label
        ya_label = q.year_ago().label
        rows.append(
            [
                q.label,
                n,
                pct_change(n, counts.get(prev_label)),
                pct_change(n, counts.get(ya_label)),
                nw,
                (nw / n) if n else None,
                pct_change(nw, note_counts.get(prev_label)),
                pct_change(nw, note_counts.get(ya_label)),
            ]
        )
    return TableData(key="quarterly_breakdown", title="Quarterly Breakdown of Number of Deals",
                    headers=HEADERS, rows=rows)
