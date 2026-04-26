"""The two counting methodologies.

Methodology A — "Deals seen in quarter Q"
    Filter on Quarter Seen == Q (fall back to Created At quarter when blank).
    Used by every breakdown metric (deals analysed, noteworthy headline,
    reasons for passing, investment stage, source, geography).

Methodology B — "Status changes in quarter Q"
    Count transitions INTO a target funnel stage during Q. Independent of
    when the deal was first seen.
    Used by funnel snapshot, funnel x stage matrix, funnel x source matrix.

Dedupe (deal_id, target_stage, quarter) so a deal that bounces in and out of
a stage in the same quarter only counts once. The duplicate transitions are
returned separately as the Re-engagements tally.
"""

from __future__ import annotations

from dataclasses import dataclass

from .mappings import FUNNEL_STAGES
from .models import Deal, DiagnosticEntry, StageTransition
from .parsers import parse_status_history
from .quarters import Quarter

# ------------------------------------------------------------ Methodology A


def quarter_for_deal(deal: Deal) -> Quarter | None:
    """Quarter Seen, falling back to Created At quarter."""
    if deal.quarter_seen_raw and deal.quarter_seen_raw.strip():
        try:
            return Quarter.from_label(deal.quarter_seen_raw.strip())
        except (ValueError, IndexError):
            pass
    if deal.created_at is not None:
        return Quarter.from_dubai_dt(deal.created_at)
    return None


def deals_in_quarter(deals: list[Deal], q: Quarter) -> list[Deal]:
    """Methodology A. Returns deals whose Quarter Seen (or Created At fallback) == q."""
    out: list[Deal] = []
    for d in deals:
        dq = quarter_for_deal(d)
        if dq is not None and dq.year == q.year and dq.q == q.q:
            out.append(d)
    return out


def deals_in_year(deals: list[Deal], year: int) -> list[Deal]:
    out: list[Deal] = []
    for d in deals:
        dq = quarter_for_deal(d)
        if dq is not None and dq.year == year:
            out.append(d)
    return out


# ------------------------------------------------------------ Methodology B


@dataclass
class FunnelCount:
    deal_count: int
    re_engagements: int
    deal_ids_counted: set[str]
    deal_ids_with_fallback: set[str]


def hydrate_transitions(deals: list[Deal]) -> list[DiagnosticEntry]:
    """Parse each deal's Status Process History into structured transitions.

    Mutates `deal.transitions` in place. Returns diagnostic entries for any
    parse failures so the diagnostics tab can show data hygiene issues.
    """
    diagnostics: list[DiagnosticEntry] = []
    for d in deals:
        result = parse_status_history(d.status_history_raw)
        d.transitions = [
            StageTransition(t.from_stage, t.to_stage, t.timestamp) for t in result.transitions
        ]
        for failure in result.failures:
            diagnostics.append(
                DiagnosticEntry(
                    deal_id=d.id,
                    deal_name=d.name,
                    kind="parse_failure",
                    detail=f"Could not parse fragment: {failure!r}",
                )
            )
    return diagnostics


def count_transitions_into_stage(
    deals: list[Deal],
    target_stage: str,
    q: Quarter,
    *,
    only_noteworthy: bool = False,
) -> FunnelCount:
    """Methodology B for one (target_stage, quarter)."""
    q_start = q.start()
    q_end = q.end()

    counted: set[str] = set()
    fallback: set[str] = set()
    re_engagements = 0

    for d in deals:
        if only_noteworthy and not d.noteworthy:
            continue

        in_quarter = [
            t
            for t in d.transitions
            if t.to_stage.strip() == target_stage
            and q_start <= t.timestamp.astimezone(q_start.tzinfo) <= q_end
        ]

        if not in_quarter:
            # Fallback: if the deal currently sits in this stage and history was empty,
            # use Deal Stage Last Updated At as the single transition timestamp.
            if (
                not d.transitions
                and d.deal_stage
                and d.deal_stage.strip() == target_stage
                and d.deal_stage_last_updated_at is not None
                and q_start <= d.deal_stage_last_updated_at.astimezone(q_start.tzinfo) <= q_end
            ):
                counted.add(d.id)
                fallback.add(d.id)
            continue

        # Dedupe by (deal_id, target_stage, quarter): the deal counts once,
        # and any extra hits become re-engagements.
        counted.add(d.id)
        if len(in_quarter) > 1:
            re_engagements += len(in_quarter) - 1

    return FunnelCount(
        deal_count=len(counted),
        re_engagements=re_engagements,
        deal_ids_counted=counted,
        deal_ids_with_fallback=fallback,
    )


def funnel_counts_for_quarter(
    deals: list[Deal],
    q: Quarter,
    *,
    only_noteworthy: bool = False,
) -> dict[str, FunnelCount]:
    return {
        stage: count_transitions_into_stage(deals, stage, q, only_noteworthy=only_noteworthy)
        for stage in FUNNEL_STAGES
    }


def funnel_counts_for_year(
    deals: list[Deal],
    year: int,
    *,
    only_noteworthy: bool = False,
) -> dict[str, FunnelCount]:
    """Sum a year by combining the four quarters' counted-deal-id sets.

    Year-level dedupe must happen across quarters, otherwise a deal that hits
    First Meeting in Q1 and again in Q2 would be double counted at the year level.
    """
    combined: dict[str, FunnelCount] = {}
    for stage in FUNNEL_STAGES:
        all_counted: set[str] = set()
        all_fallback: set[str] = set()
        re_eng = 0
        for q_idx in (1, 2, 3, 4):
            fc = count_transitions_into_stage(
                deals, stage, Quarter(year, q_idx), only_noteworthy=only_noteworthy
            )
            # Re-engagements within a quarter
            re_eng += fc.re_engagements
            # Re-engagements across quarters (deal hit stage in multiple quarters)
            overlap = all_counted & fc.deal_ids_counted
            re_eng += len(overlap)
            all_counted |= fc.deal_ids_counted
            all_fallback |= fc.deal_ids_with_fallback
        combined[stage] = FunnelCount(
            deal_count=len(all_counted),
            re_engagements=re_eng,
            deal_ids_counted=all_counted,
            deal_ids_with_fallback=all_fallback,
        )
    return combined


# ------------------------------------------------------------ Helpers


def pct_change(curr: float, prior: float | None) -> float | None:
    if prior is None or prior == 0:
        return None
    return (curr - prior) / prior


def safe_ratio(numer: float, denom: float | None) -> float | None:
    if denom is None or denom == 0:
        return None
    return numer / denom


__all__ = [
    "FunnelCount",
    "quarter_for_deal",
    "deals_in_quarter",
    "deals_in_year",
    "hydrate_transitions",
    "count_transitions_into_stage",
    "funnel_counts_for_quarter",
    "funnel_counts_for_year",
    "pct_change",
    "safe_ratio",
]
