"""§6.18 BECO Target vs Actual (quarterly).

The BECO Target column is manually maintained — the orchestrator MUST NOT
overwrite it. We compute UAE and KSA columns; the diff engine preserves
the BECO Target column verbatim from the Sheet.

Investment-stage rows: Pre-Seed, Seed, Pre-Series A, Series A.
"""

from __future__ import annotations

from ..mappings import INVESTMENT_STAGES, map_geography, map_investment_stage
from ..metrics import deals_in_quarter
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = ["Quarter", "Deal Stage", "BECO Target", "UAE", "KSA"]


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        for stage in INVESTMENT_STAGES:
            uae = 0
            ksa = 0
            for d in in_q:
                if map_investment_stage(d.target_raise_type) != stage:
                    continue
                geo = map_geography(d.location_raw)
                if geo == "UAE":
                    uae += 1
                elif geo == "KSA":
                    ksa += 1
            # BECO Target left as None — diff engine preserves the existing sheet cell.
            rows.append([q.label, stage, None, uae, ksa])
    return TableData(
        key="beco_target_quarterly",
        title="BECO Target vs Actual (quarterly)",
        headers=HEADERS,
        rows=rows,
        preserved_columns=["BECO Target"],
    )
