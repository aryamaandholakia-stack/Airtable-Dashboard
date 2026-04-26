"""§6.7 Quarterly Investment Stage Breakdown and §6.8 Yearly variant."""

from __future__ import annotations

from collections import Counter

from ..mappings import INVESTMENT_STAGES, map_investment_stage
from ..metrics import deals_in_quarter, deals_in_year, pct_change, safe_ratio
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = [
    "Quarter",
    "Investment Stage",
    "Number of Deals",
    "QoQ Change",
    "YoY Change",
    "Number of Noteworthy",
    "QoQ Change",
    "YoY Change",
    "Conversion Rate",
]


def _by_stage(deals: list[Deal]) -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    nw_counts: Counter[str] = Counter()
    for d in deals:
        s = map_investment_stage(d.target_raise_type)
        if s is None:
            continue
        counts[s] += 1
        if d.noteworthy:
            nw_counts[s] += 1
    return counts, nw_counts


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    by_q: dict[str, tuple[Counter[str], Counter[str]]] = {}
    for q in quarters:
        by_q[q.label] = _by_stage(deals_in_quarter(deals, q))

    rows: list[list] = []
    for q in quarters:
        counts, nw = by_q[q.label]
        prev_counts, prev_nw = by_q.get(q.previous().label, (Counter(), Counter()))
        ya_counts, ya_nw = by_q.get(q.year_ago().label, (Counter(), Counter()))
        for stage in INVESTMENT_STAGES:
            n = counts[stage]
            n_nw = nw[stage]
            rows.append(
                [
                    q.label,
                    stage,
                    n,
                    pct_change(n, prev_counts.get(stage)),
                    pct_change(n, ya_counts.get(stage)),
                    n_nw,
                    pct_change(n_nw, prev_nw.get(stage)),
                    pct_change(n_nw, ya_nw.get(stage)),
                    safe_ratio(n_nw, n),
                ]
            )
    return TableData(
        key="investment_stage_quarterly",
        title="Quarterly Investment Stage Breakdown",
        headers=HEADERS,
        rows=rows,
    )


YEARLY_HEADERS = ["Year"] + HEADERS[1:]


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    by_y: dict[int, tuple[Counter[str], Counter[str]]] = {}
    for y in years:
        by_y[y] = _by_stage(deals_in_year(deals, y))

    rows: list[list] = []
    for y in years:
        counts, nw = by_y[y]
        prev_counts, prev_nw = by_y.get(y - 1, (Counter(), Counter()))
        for stage in INVESTMENT_STAGES:
            n = counts[stage]
            n_nw = nw[stage]
            rows.append(
                [
                    y,
                    stage,
                    n,
                    None,
                    pct_change(n, prev_counts.get(stage)),
                    n_nw,
                    None,
                    pct_change(n_nw, prev_nw.get(stage)),
                    safe_ratio(n_nw, n),
                ]
            )
    return TableData(
        key="investment_stage_yearly",
        title="Yearly Investment Stage Breakdown",
        headers=YEARLY_HEADERS,
        rows=rows,
    )
