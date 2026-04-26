"""§6.11 Quarterly Source of Discovery breakdown and §6.12 Yearly variant."""

from __future__ import annotations

from collections import Counter

from ..mappings import SOURCE_BUCKETS, map_source
from ..metrics import deals_in_quarter, deals_in_year, pct_change, safe_ratio
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = [
    "Quarter",
    "Source",
    "Number of Deals",
    "QoQ Change",
    "YoY Change",
    "Number of Noteworthy",
    "QoQ Change",
    "YoY Change",
    "Conversion Rate",
]


def _by_source(deals: list[Deal]) -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    nw: Counter[str] = Counter()
    for d in deals:
        b = map_source(d.source_of_discovery_raw)
        counts[b] += 1
        if d.noteworthy:
            nw[b] += 1
    return counts, nw


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    by_q: dict[str, tuple[Counter[str], Counter[str]]] = {}
    for q in quarters:
        by_q[q.label] = _by_source(deals_in_quarter(deals, q))
    rows: list[list] = []
    for q in quarters:
        c, nw = by_q[q.label]
        prev_c, prev_nw = by_q.get(q.previous().label, (Counter(), Counter()))
        ya_c, ya_nw = by_q.get(q.year_ago().label, (Counter(), Counter()))
        for src in SOURCE_BUCKETS:
            n = c[src]
            n_nw = nw[src]
            rows.append(
                [
                    q.label,
                    src,
                    n,
                    pct_change(n, prev_c.get(src)),
                    pct_change(n, ya_c.get(src)),
                    n_nw,
                    pct_change(n_nw, prev_nw.get(src)),
                    pct_change(n_nw, ya_nw.get(src)),
                    safe_ratio(n_nw, n),
                ]
            )
    return TableData(
        key="source_breakdown_quarterly",
        title="Quarterly Source of Discovery breakdown",
        headers=HEADERS,
        rows=rows,
    )


YEARLY_HEADERS = ["Year"] + HEADERS[1:]


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    by_y: dict[int, tuple[Counter[str], Counter[str]]] = {}
    for y in years:
        by_y[y] = _by_source(deals_in_year(deals, y))
    rows: list[list] = []
    for y in years:
        c, nw = by_y[y]
        prev_c, prev_nw = by_y.get(y - 1, (Counter(), Counter()))
        for src in SOURCE_BUCKETS:
            n = c[src]
            n_nw = nw[src]
            rows.append(
                [
                    y,
                    src,
                    n,
                    None,
                    pct_change(n, prev_c.get(src)),
                    n_nw,
                    None,
                    pct_change(n_nw, prev_nw.get(src)),
                    safe_ratio(n_nw, n),
                ]
            )
    return TableData(
        key="source_breakdown_yearly",
        title="Yearly Source of Discovery breakdown",
        headers=YEARLY_HEADERS,
        rows=rows,
    )
