"""GET /api/diagnostics — parse failures, fallbacks, hygiene issues."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, Request

from ..auth import CurrentUser, current_user
from ..cache import Cache
from ..orchestrator import _diagnostics_for, fetch_deals
from ..parsers import parse_status_history

router = APIRouter()


def _cache(request: Request) -> Cache:
    return request.app.state.cache


@router.get("/api/diagnostics")
async def diagnostics(
    request: Request,
    user: CurrentUser = Depends(current_user),
):
    cache = _cache(request)
    deals, summary = await fetch_deals(fresh=False, cache=cache)
    parse_diags: list[dict] = []
    for d in deals:
        result = parse_status_history(d.status_history_raw)
        for failure in result.failures:
            parse_diags.append(
                {
                    "deal_id": d.id,
                    "deal_name": d.name,
                    "kind": "parse_failure",
                    "detail": f"Could not parse fragment: {failure!r}",
                }
            )
    fallback_and_hygiene = [asdict(e) for e in _diagnostics_for(deals)]
    return {
        "summary": {
            "total_fetched": summary.total_fetched,
            "total_included": summary.total_included,
            "excluded_growth": summary.excluded_growth,
            "excluded_blank_vintage": summary.excluded_blank_vintage,
        },
        "excluded_records": summary.excluded_records,
        "issues": parse_diags + fallback_and_hygiene,
    }
