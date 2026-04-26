"""§6.15 Geography — Number of Noteworthy (quarterly)."""

from __future__ import annotations

from collections import Counter

from ..mappings import GEO_BUCKETS, map_geography
from ..metrics import deals_in_quarter
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = ["Quarter", "Geography", "Number of Noteworthy"]


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        c: Counter[str] = Counter()
        for d in in_q:
            if d.noteworthy:
                c[map_geography(d.location_raw)] += 1
        for g in GEO_BUCKETS:
            rows.append([q.label, g, c.get(g, 0)])
    return TableData(
        key="geography_noteworthy_quarterly",
        title="Geography — Number of Noteworthy (quarterly)",
        headers=HEADERS,
        rows=rows,
    )
