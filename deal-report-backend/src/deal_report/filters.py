"""The Vintage filter — the single chokepoint that drops Growth and blank-vintage
deals before any metric ever sees the data."""

from __future__ import annotations

from .mappings import VINTAGE_ALLOWED, VINTAGE_GROWTH
from .models import Deal


def vintage_kept(deal: Deal) -> bool:
    return deal.vintage in VINTAGE_ALLOWED


def vintage_excluded_reason(deal: Deal) -> str | None:
    """Return None if the deal is kept, else the reason it was excluded."""
    if deal.vintage in VINTAGE_ALLOWED:
        return None
    if deal.vintage == VINTAGE_GROWTH:
        return "Growth"
    if deal.vintage is None or not str(deal.vintage).strip():
        return "Blank Vintage"
    return f"Unknown Vintage: {deal.vintage}"


def apply_vintage_filter(deals: list[Deal]) -> tuple[list[Deal], list[dict]]:
    """Return (kept, excluded). Excluded items carry minimal metadata for the
    diagnostics panel."""
    kept: list[Deal] = []
    excluded: list[dict] = []
    for d in deals:
        reason = vintage_excluded_reason(d)
        if reason is None:
            kept.append(d)
        else:
            excluded.append(
                {
                    "id": d.id,
                    "name": d.name,
                    "quarter_seen": d.quarter_seen_raw,
                    "reason": reason,
                }
            )
    return kept, excluded
