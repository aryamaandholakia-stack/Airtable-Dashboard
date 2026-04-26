"""§6.17 Re-engagements (quarterly).

Count cases where the same deal entered the same funnel stage more than once
in a quarter, summed across all stages and deals.
"""

from __future__ import annotations

from ..metrics import funnel_counts_for_quarter
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = ["Quarter", "Re-engagements"]


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    rows: list[list] = []
    for q in quarters:
        fc = funnel_counts_for_quarter(deals, q)
        total = sum(stage_fc.re_engagements for stage_fc in fc.values())
        rows.append([q.label, total])
    return TableData(
        key="re_engagements_quarterly",
        title="Re-engagements (quarterly)",
        headers=HEADERS,
        rows=rows,
    )
