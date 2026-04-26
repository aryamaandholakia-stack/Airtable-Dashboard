"""GET /api/data?quarter=2026-Q1&fresh=true — full report payload."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from ..auth import CurrentUser, current_user
from ..cache import Cache
from ..orchestrator import build_report, fetch_deals
from ..quarters import Quarter

router = APIRouter()


def _cache(request: Request) -> Cache:
    return request.app.state.cache


@router.get("/api/data")
async def get_data(
    request: Request,
    quarter: str = Query(..., description="e.g. 2026-Q1"),
    fresh: bool = Query(False),
    user: CurrentUser = Depends(current_user),
):
    try:
        q = Quarter.from_label(quarter)
    except (ValueError, IndexError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    cache = _cache(request)
    deals, summary = await fetch_deals(fresh=fresh, cache=cache)
    tables = build_report(deals, q)

    summary_dict = asdict(summary)
    if "fetched_at" in summary_dict:
        summary_dict["fetched_at"] = summary.fetched_at.isoformat()

    return {
        "quarter": q.label,
        "user": {"email": user.email, "role": user.role},
        "summary": summary_dict,
        "tables": {k: t.to_dict() for k, t in tables.items()},
    }
