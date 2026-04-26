"""§6.13 Funnel x Source matrix (quarterly) and §6.14 Yearly variant."""

from __future__ import annotations

from collections import Counter

from ..mappings import FUNNEL_STAGES, SOURCE_BUCKETS, map_source
from ..metrics import (
    deals_in_quarter,
    deals_in_year,
    funnel_counts_for_quarter,
    funnel_counts_for_year,
)
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS_QUARTERLY = ["Quarter", "Deal Stage"] + list(SOURCE_BUCKETS) + ["Sum"]
HEADERS_YEARLY = ["Year", "Deal Stage"] + list(SOURCE_BUCKETS) + ["Sum"]


def _split(deal_ids: set[str], lookup: dict[str, Deal]) -> Counter[str]:
    c: Counter[str] = Counter()
    for did in deal_ids:
        d = lookup.get(did)
        if d is None:
            continue
        c[map_source(d.source_of_discovery_raw)] += 1
    return c


def _row(period_label: str, stage_label: str, counter: Counter[str]) -> list:
    cells = [counter.get(s, 0) for s in SOURCE_BUCKETS]
    return [period_label, stage_label, *cells, sum(cells)]


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    lookup = {d.id: d for d in deals}
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        rows.append(_row(q.label, "Total Deals Analysed", _split({d.id for d in in_q}, lookup)))
        fc = funnel_counts_for_quarter(deals, q)
        for stage in FUNNEL_STAGES:
            rows.append(_row(q.label, stage, _split(fc[stage].deal_ids_counted, lookup)))
        nw_ids = {d.id for d in in_q if d.noteworthy}
        rows.append(_row(q.label, "Noteworthy", _split(nw_ids, lookup)))
    return TableData(
        key="funnel_x_source_quarterly",
        title="Funnel x Source matrix (quarterly)",
        headers=HEADERS_QUARTERLY,
        rows=rows,
    )


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    lookup = {d.id: d for d in deals}
    rows: list[list] = []
    for y in years:
        in_y = deals_in_year(deals, y)
        rows.append(_row(str(y), "Total Deals Analysed", _split({d.id for d in in_y}, lookup)))
        fc = funnel_counts_for_year(deals, y)
        for stage in FUNNEL_STAGES:
            rows.append(_row(str(y), stage, _split(fc[stage].deal_ids_counted, lookup)))
        nw_ids = {d.id for d in in_y if d.noteworthy}
        rows.append(_row(str(y), "Noteworthy", _split(nw_ids, lookup)))
    return TableData(
        key="funnel_x_source_yearly",
        title="Funnel x Source matrix (yearly)",
        headers=HEADERS_YEARLY,
        rows=rows,
    )
