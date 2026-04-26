"""§6.3 Quarterly Funnel Snapshot and §6.4 Yearly Funnel Snapshot.

5 rows per quarter/year:
  Total Deals Analysed (Methodology A)
  First Meeting / Second Meeting / Partner Meeting / IC (Methodology B)
"""

from __future__ import annotations

from ..mappings import FUNNEL_STAGES
from ..metrics import (
    FunnelCount,
    deals_in_quarter,
    deals_in_year,
    funnel_counts_for_quarter,
    funnel_counts_for_year,
    pct_change,
    safe_ratio,
)
from ..models import Deal
from ..quarters import Quarter
from . import TableData

HEADERS = [
    "Quarter",
    "Deal Stage",
    "Deal Count",
    "QoQ Absolute Change",
    "QoQ Change",
    "YoY Absolute Change",
    "YoY Change",
    "% Deals Analysed",
    "Overall Progression Rate",
    "Noteworthy",
    "QoQ Change",
    "YoY Change",
    "% Deals Analysed",
    "Noteworthy Progression Rate",
]


def _row(
    label: str,
    stage: str,
    count: int,
    nw_count: int,
    total_analysed: int,
    nw_total_analysed: int,
    prior_stage_count: int | None,
    prior_stage_nw_count: int | None,
    qoq_count: int | None,
    qoq_nw: int | None,
    yoy_count: int | None,
    yoy_nw: int | None,
) -> list:
    abs_qoq = (count - qoq_count) if qoq_count is not None else None
    abs_yoy = (count - yoy_count) if yoy_count is not None else None
    pct_qoq = pct_change(count, qoq_count)
    pct_yoy = pct_change(count, yoy_count)
    nw_qoq = pct_change(nw_count, qoq_nw)
    nw_yoy = pct_change(nw_count, yoy_nw)
    return [
        label,
        stage,
        count,
        abs_qoq,
        pct_qoq,
        abs_yoy,
        pct_yoy,
        safe_ratio(count, total_analysed),
        safe_ratio(count, prior_stage_count),
        nw_count,
        nw_qoq,
        nw_yoy,
        safe_ratio(nw_count, nw_total_analysed),
        safe_ratio(nw_count, prior_stage_nw_count),
    ]


def build_quarterly(deals: list[Deal], quarters: list[Quarter]) -> TableData:
    # Pre-compute everything keyed by quarter label so we can do QoQ/YoY lookups.
    analysed: dict[str, int] = {}
    analysed_nw: dict[str, int] = {}
    funnel: dict[str, dict[str, FunnelCount]] = {}
    funnel_nw: dict[str, dict[str, FunnelCount]] = {}
    for q in quarters:
        in_q = deals_in_quarter(deals, q)
        analysed[q.label] = len(in_q)
        analysed_nw[q.label] = sum(1 for d in in_q if d.noteworthy)
        funnel[q.label] = funnel_counts_for_quarter(deals, q)
        funnel_nw[q.label] = funnel_counts_for_quarter(deals, q, only_noteworthy=True)

    rows: list[list] = []
    for q in quarters:
        prev = q.previous().label
        ya = q.year_ago().label
        # Total Deals Analysed row
        rows.append(
            _row(
                q.label,
                "Total Deals Analysed",
                analysed[q.label],
                analysed_nw[q.label],
                analysed[q.label],
                analysed_nw[q.label],
                None,
                None,
                analysed.get(prev),
                analysed_nw.get(prev),
                analysed.get(ya),
                analysed_nw.get(ya),
            )
        )
        prior_count = analysed[q.label]
        prior_nw = analysed_nw[q.label]
        for stage in FUNNEL_STAGES:
            fc = funnel[q.label][stage]
            fc_nw = funnel_nw[q.label][stage]
            qoq = funnel.get(prev, {}).get(stage)
            qoq_nw = funnel_nw.get(prev, {}).get(stage)
            yoy = funnel.get(ya, {}).get(stage)
            yoy_nw = funnel_nw.get(ya, {}).get(stage)
            rows.append(
                _row(
                    q.label,
                    stage,
                    fc.deal_count,
                    fc_nw.deal_count,
                    analysed[q.label],
                    analysed_nw[q.label],
                    prior_count,
                    prior_nw,
                    qoq.deal_count if qoq else None,
                    qoq_nw.deal_count if qoq_nw else None,
                    yoy.deal_count if yoy else None,
                    yoy_nw.deal_count if yoy_nw else None,
                )
            )
            prior_count = fc.deal_count
            prior_nw = fc_nw.deal_count

    return TableData(key="funnel_snapshot_quarterly", title="Quarterly Funnel Snapshot",
                    headers=HEADERS, rows=rows)


YEARLY_HEADERS = ["Year"] + HEADERS[1:]


def build_yearly(deals: list[Deal], years: list[int]) -> TableData:
    analysed: dict[int, int] = {}
    analysed_nw: dict[int, int] = {}
    funnel: dict[int, dict[str, FunnelCount]] = {}
    funnel_nw: dict[int, dict[str, FunnelCount]] = {}
    for y in years:
        in_y = deals_in_year(deals, y)
        analysed[y] = len(in_y)
        analysed_nw[y] = sum(1 for d in in_y if d.noteworthy)
        funnel[y] = funnel_counts_for_year(deals, y)
        funnel_nw[y] = funnel_counts_for_year(deals, y, only_noteworthy=True)

    rows: list[list] = []
    for y in years:
        prev = y - 1
        rows.append(
            _row(
                str(y),
                "Total Deals Analysed",
                analysed[y],
                analysed_nw[y],
                analysed[y],
                analysed_nw[y],
                None,
                None,
                analysed.get(prev),
                analysed_nw.get(prev),
                None,
                None,
            )
        )
        prior_count = analysed[y]
        prior_nw = analysed_nw[y]
        for stage in FUNNEL_STAGES:
            fc = funnel[y][stage]
            fc_nw = funnel_nw[y][stage]
            yoy = funnel.get(prev, {}).get(stage)
            yoy_nw = funnel_nw.get(prev, {}).get(stage)
            rows.append(
                _row(
                    str(y),
                    stage,
                    fc.deal_count,
                    fc_nw.deal_count,
                    analysed[y],
                    analysed_nw[y],
                    prior_count,
                    prior_nw,
                    yoy.deal_count if yoy else None,
                    yoy_nw.deal_count if yoy_nw else None,
                    None,
                    None,
                )
            )
            prior_count = fc.deal_count
            prior_nw = fc_nw.deal_count
    return TableData(key="funnel_snapshot_yearly", title="Yearly Funnel Snapshot",
                    headers=YEARLY_HEADERS, rows=rows)
