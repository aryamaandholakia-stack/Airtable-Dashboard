"""POST /api/push — writer-only. Recompute, diff, write, log."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from ..auth import CurrentUser, current_user, require_writer
from ..cache import Cache
from ..diff import diff_all, write_diff
from ..orchestrator import build_report, fetch_deals
from ..quarters import Quarter
from ..sheets_client import SheetsClient

router = APIRouter()

HISTORY_KEY = "deal-report:push-history"


class PushBody(BaseModel):
    quarter: str = Field(..., description="e.g. 2026-Q1")
    sections: list[str] | None = None
    dry_run: bool = False


def _cache(request: Request) -> Cache:
    return request.app.state.cache


@router.post("/api/push")
async def push(
    request: Request,
    body: PushBody = Body(...),
    user: CurrentUser = Depends(current_user),
):
    require_writer(user)
    try:
        q = Quarter.from_label(body.quarter)
    except (ValueError, IndexError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    cache = _cache(request)
    deals, _summary = await fetch_deals(fresh=True, cache=cache)
    tables = build_report(deals, q)
    if body.sections:
        tables = {k: v for k, v in tables.items() if k in set(body.sections)}

    sheets = SheetsClient()
    diff_summary = diff_all(sheets, tables)

    response: dict = {
        "quarter": q.label,
        "user": user.email,
        "dry_run": body.dry_run,
        "unmapped": diff_summary.unmapped,
        "diffs": [
            {
                "table_key": d.table_key,
                "tab": d.tab,
                "range": d.range_a1,
                "changed": d.changed,
                "preserved": d.preserved_count,
                "cells": [asdict(c) for c in d.cells if (not c.preserved and c.old != c.new)],
            }
            for d in diff_summary.diffs
        ],
        "total_changed": diff_summary.total_changed,
        "total_preserved": diff_summary.total_preserved,
    }

    if body.dry_run:
        return response

    write_results = write_diff(sheets, diff_summary, tables)
    response["writes"] = write_results
    response["write_failures"] = [w for w in write_results if not w.get("ok")]
    cache.push_history(
        HISTORY_KEY,
        {
            "ts": datetime.now(tz=UTC).isoformat(),
            "user": user.email,
            "quarter": q.label,
            "sections": body.sections or [],
            "total_changed": diff_summary.total_changed,
            "total_preserved": diff_summary.total_preserved,
            "failures": response["write_failures"],
        },
    )
    return response


@router.get("/api/history")
async def history(
    request: Request,
    user: CurrentUser = Depends(current_user),
):
    cache = _cache(request)
    return {"history": cache.list_history(HISTORY_KEY, limit=200)}
