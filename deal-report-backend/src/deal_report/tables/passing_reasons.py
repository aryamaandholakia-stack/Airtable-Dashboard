"""§6.5 Quarterly Passing Reason Analysis and §6.6 Yearly variant.

Methodology A. Multi-select reasons each contribute to their respective count.
Sheet labels are rewritten via mappings.reason_label_for_sheet.
"""

from __future__ import annotations

from collections import Counter

from ..mappings import REASONS_FOR_PASSING_CANONICAL, reason_label_for_sheet
from ..metrics import deals_in_quarter, deals_in_year
from ..models import Deal
from ..quarters import Quarter
from . import TableData

QUARTERLY_HEADERS = ["Quarter", "Reason", "Count", "Percentage of Quarter"]
YEARLY_HEADERS = ["Year", "Reason", "Count", "Percentage of Quarter", "Rank"]


def _count_reasons(deals: list[Deal]) -> Counter[str]:
    c: Counter[str] = Counter()
    for d in deals:
        for r in d.reasons_for_passing:
            r = r.strip()
            if r:
                c[r] += 1
    return c


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        total = len(in_q)
        counts = _count_reasons(in_q)
        ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        for raw, n in ordered:
            rows.append(
                [q.label, reason_label_for_sheet(raw), n, (n / total) if total else None]
            )
    return TableData(
        key="passing_reasons_quarterly",
        title="Quarterly Passing Reason Analysis",
        headers=QUARTERLY_HEADERS,
        rows=rows,
    )


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    rows: list[list] = []
    for y in years:
        in_y = deals_in_year(deals, y)
        total = len(in_y)
        counts = _count_reasons(in_y)
        ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        for rank, (raw, n) in enumerate(ordered, start=1):
            rows.append(
                [
                    y,
                    reason_label_for_sheet(raw),
                    n,
                    (n / total) if total else None,
                    rank,
                ]
            )
    return TableData(
        key="passing_reasons_yearly",
        title="Yearly Passing Reason Analysis",
        headers=YEARLY_HEADERS,
        rows=rows,
    )


# Suppress unused-import warnings for the canonical list (kept for explicit doc / iteration use).
_ = REASONS_FOR_PASSING_CANONICAL
