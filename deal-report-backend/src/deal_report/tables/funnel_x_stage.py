"""§6.9 Funnel x Investment Stage matrix (quarterly) and §6.10 Yearly variant.

6 rows per period: Total Deals Analysed, First Meeting, Second Meeting,
Partner Meeting, IC, Noteworthy. Total Deals Analysed and Noteworthy use
Methodology A; the four funnel rows use Methodology B.
"""

from __future__ import annotations

from collections import Counter

from ..mappings import FUNNEL_STAGES, INVESTMENT_STAGES, map_investment_stage
from ..metrics import (
    deals_in_quarter,
    deals_in_year,
    funnel_counts_for_quarter,
    funnel_counts_for_year,
)
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS_QUARTERLY = ["Quarter", "Deal Stage"] + list(INVESTMENT_STAGES) + ["Sum"]
HEADERS_YEARLY = ["Year", "Deal Stage"] + list(INVESTMENT_STAGES) + ["Sum"]


def _stage_split(deal_ids: set[str], deal_lookup: dict[str, Deal]) -> Counter[str]:
    c: Counter[str] = Counter()
    for did in deal_ids:
        d = deal_lookup.get(did)
        if d is None:
            continue
        s = map_investment_stage(d.target_raise_type)
        if s is None:
            continue
        c[s] += 1
    return c


def _matrix_row(period_label: str, stage_label: str, counter: Counter[str]) -> list:
    cells = [counter.get(s, 0) for s in INVESTMENT_STAGES]
    return [period_label, stage_label, *cells, sum(cells)]


def _ids_of(deals: list[Deal]) -> set[str]:
    return {d.id for d in deals}


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    lookup = {d.id: d for d in deals}
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        # Total Deals Analysed (Methodology A)
        rows.append(_matrix_row(q.label, "Total Deals Analysed", _stage_split(_ids_of(in_q), lookup)))
        # Funnel rows (Methodology B)
        fc = funnel_counts_for_quarter(deals, q)
        for stage in FUNNEL_STAGES:
            rows.append(_matrix_row(q.label, stage, _stage_split(fc[stage].deal_ids_counted, lookup)))
        # Noteworthy (Methodology A, restricted to noteworthy)
        nw_ids = {d.id for d in in_q if d.noteworthy}
        rows.append(_matrix_row(q.label, "Noteworthy", _stage_split(nw_ids, lookup)))
    return TableData(
        key="funnel_x_stage_quarterly",
        title="Funnel x Investment Stage matrix (quarterly)",
        headers=HEADERS_QUARTERLY,
        rows=rows,
    )


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    lookup = {d.id: d for d in deals}
    rows: list[list] = []
    for y in years:
        in_y = deals_in_year(deals, y)
        rows.append(_matrix_row(str(y), "Total Deals Analysed", _stage_split(_ids_of(in_y), lookup)))
        fc = funnel_counts_for_year(deals, y)
        for stage in FUNNEL_STAGES:
            rows.append(_matrix_row(str(y), stage, _stage_split(fc[stage].deal_ids_counted, lookup)))
        nw_ids = {d.id for d in in_y if d.noteworthy}
        rows.append(_matrix_row(str(y), "Noteworthy", _stage_split(nw_ids, lookup)))
    return TableData(
        key="funnel_x_stage_yearly",
        title="Funnel x Investment Stage matrix (yearly)",
        headers=HEADERS_YEARLY,
        rows=rows,
    )
