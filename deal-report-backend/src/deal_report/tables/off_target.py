"""§6.19 Off-Target Deals.

Deals where Target Valuation is more than 25% above or below the BECO Target
for that stage. The BECO Target value lives in the Sheet (manually
maintained); the orchestrator receives it via `beco_target_by_stage`.
"""

from __future__ import annotations

from ..mappings import map_geography, map_investment_stage
from ..metrics import deals_in_quarter
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = [
    "Quarter",
    "Company",
    "Geography",
    "Stage",
    "Revenue",
    "Target Valuation",
    "BECO Target",
    "Delta",
    "Multiple",
]

THRESHOLD = 0.25


def build_quarterly(
    deals: list[Deal],
    quarters: list[Quarter],
    *,
    beco_target_by_stage: dict[str, float] | None = None,
) -> TableData:
    targets = beco_target_by_stage or {}
    rows: list[list] = []
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        for d in in_q:
            stage = map_investment_stage(d.target_raise_type)
            if stage is None or d.target_valuation is None:
                continue
            beco_target = targets.get(stage)
            if not beco_target:
                continue
            delta = d.target_valuation - beco_target
            multiple = d.target_valuation / beco_target if beco_target else None
            if multiple is None:
                continue
            if abs(multiple - 1) <= THRESHOLD:
                continue
            rows.append(
                [
                    q.label,
                    d.name,
                    map_geography(d.location_raw),
                    stage,
                    d.revenue,
                    d.target_valuation,
                    beco_target,
                    delta,
                    multiple,
                ]
            )
    return TableData(
        key="off_target_deals",
        title="Off-Target Deals",
        headers=HEADERS,
        rows=rows,
    )
