"""§6.16 Source of Discovery — Number of Noteworthy (quarterly + yearly)."""

from __future__ import annotations

from collections import Counter

from ..mappings import SOURCE_BUCKETS, map_source
from ..metrics import deals_in_quarter, deals_in_year
from ..models import Deal
from ..quarters import Quarter
from . import TableData

QUARTERLY_HEADERS = ["Quarter", "Source", "Number of Noteworthy"]
YEARLY_HEADERS = ["Year", "Source", "Number of Noteworthy"]


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        c: Counter[str] = Counter()
        for d in in_q:
            if d.noteworthy:
                c[map_source(d.source_of_discovery_raw)] += 1
        for src in SOURCE_BUCKETS:
            rows.append([q.label, src, c.get(src, 0)])
    return TableData(
        key="source_noteworthy_quarterly",
        title="Source of Discovery — Number of Noteworthy (quarterly)",
        headers=QUARTERLY_HEADERS,
        rows=rows,
    )


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    rows: list[list] = []
    for y in years:
        in_y = deals_in_year(deals, y)
        c: Counter[str] = Counter()
        for d in in_y:
            if d.noteworthy:
                c[map_source(d.source_of_discovery_raw)] += 1
        for src in SOURCE_BUCKETS:
            rows.append([y, src, c.get(src, 0)])
    return TableData(
        key="source_noteworthy_yearly",
        title="Source of Discovery — Number of Noteworthy (yearly)",
        headers=YEARLY_HEADERS,
        rows=rows,
    )
