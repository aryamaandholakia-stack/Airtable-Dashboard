"""Compute the entire report payload for a quarter (and the related yearly tables).

Pipeline:
  fetch -> apply_vintage_filter -> hydrate_transitions -> build every §6 table.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from .airtable_client import AirtableClient
from .cache import Cache
from .config import get_settings
from .filters import apply_vintage_filter
from .metrics import hydrate_transitions, quarter_for_deal
from .models import Deal, DiagnosticEntry, FetchSummary
from .quarters import Quarter, quarters_between
from .tables import (
    TableData,
    beco_target,
    funnel_snapshot,
    funnel_x_source,
    funnel_x_stage,
    geography_noteworthy,
    investment_stage,
    off_target,
    passing_reasons,
    quarterly_breakdown,
    re_engagements,
    source_breakdown,
    source_noteworthy,
    yearly_breakdown,
)

log = logging.getLogger(__name__)

CACHE_KEY = "deal-report:airtable:deals:v1"


@dataclass
class ReportPayload:
    quarter: str
    summary: dict
    diagnostics: list[dict]
    tables: dict[str, dict]


def _serialize_deals(deals: list[Deal]) -> list[dict]:
    out = []
    for d in deals:
        item = asdict(d)
        # asdict converts dataclasses but leaves datetimes; serialise them.
        for k, v in list(item.items()):
            if isinstance(v, datetime):
                item[k] = v.isoformat()
        # transitions are dataclasses too — already handled by asdict, but normalise dt
        item["transitions"] = [
            {
                "from_stage": t["from_stage"],
                "to_stage": t["to_stage"],
                "timestamp": (
                    t["timestamp"].isoformat()
                    if isinstance(t["timestamp"], datetime)
                    else t["timestamp"]
                ),
                "used_fallback": t.get("used_fallback", False),
            }
            for t in item.get("transitions", [])
        ]
        out.append(item)
    return out


async def fetch_deals(*, fresh: bool, cache: Cache) -> tuple[list[Deal], FetchSummary]:
    """Returns (filtered deals, summary). Applies vintage filter once, here."""
    settings = get_settings()
    cache_hit = False

    cached = None if fresh else cache.get_json(CACHE_KEY)
    if cached is not None:
        cache_hit = True
        # The cache stores already-filtered deals to keep the chokepoint tight.
        # We re-hydrate Deal objects.
        from datetime import datetime as _dt

        from .models import StageTransition

        deals: list[Deal] = []
        for item in cached["deals"]:
            for k in (
                "created_at",
                "deal_stage_last_updated_at",
                "noteworthy_updated_at",
                "pass_date",
            ):
                if item.get(k):
                    item[k] = _dt.fromisoformat(item[k])
            transitions = []
            for t in item.pop("transitions", []):
                ts = t["timestamp"]
                if isinstance(ts, str):
                    ts = _dt.fromisoformat(ts)
                transitions.append(
                    StageTransition(
                        t.get("from_stage"),
                        t["to_stage"],
                        ts,
                        t.get("used_fallback", False),
                    )
                )
            d = Deal(**item)
            d.transitions = transitions
            deals.append(d)
        summary = FetchSummary(
            total_fetched=cached["summary"]["total_fetched"],
            total_included=cached["summary"]["total_included"],
            excluded_growth=cached["summary"]["excluded_growth"],
            excluded_blank_vintage=cached["summary"]["excluded_blank_vintage"],
            excluded_records=cached["summary"]["excluded_records"],
            fetched_at=datetime.fromisoformat(cached["summary"]["fetched_at"]),
            cache_hit=True,
        )
        return deals, summary

    async with AirtableClient(settings) as client:
        all_deals = await client.fetch_all_deals()

    kept, excluded = apply_vintage_filter(all_deals)
    growth_n = sum(1 for e in excluded if e["reason"] == "Growth")
    blank_n = sum(1 for e in excluded if e["reason"] == "Blank Vintage")
    summary = FetchSummary(
        total_fetched=len(all_deals),
        total_included=len(kept),
        excluded_growth=growth_n,
        excluded_blank_vintage=blank_n,
        excluded_records=excluded,
        fetched_at=datetime.now(tz=UTC),
        cache_hit=cache_hit,
    )
    # Hydrate transitions once, after filter, before caching.
    hydrate_transitions(kept)
    cache.set_json(
        CACHE_KEY,
        {
            "deals": _serialize_deals(kept),
            "summary": {
                "total_fetched": summary.total_fetched,
                "total_included": summary.total_included,
                "excluded_growth": summary.excluded_growth,
                "excluded_blank_vintage": summary.excluded_blank_vintage,
                "excluded_records": summary.excluded_records,
                "fetched_at": summary.fetched_at.isoformat(),
            },
        },
        ttl=settings.airtable_cache_ttl,
    )
    return kept, summary


def _diagnostics_for(deals: list[Deal]) -> list[DiagnosticEntry]:
    out: list[DiagnosticEntry] = []
    for d in deals:
        if not (d.quarter_seen_raw and d.quarter_seen_raw.strip()):
            out.append(
                DiagnosticEntry(
                    deal_id=d.id,
                    deal_name=d.name,
                    kind="blank_quarter_seen",
                    detail=(
                        f"Falling back to Created At quarter ("
                        f"{quarter_for_deal(d).label if quarter_for_deal(d) else 'unknown'})"
                    ),
                )
            )
        if not d.transitions and d.deal_stage and d.deal_stage_last_updated_at:
            out.append(
                DiagnosticEntry(
                    deal_id=d.id,
                    deal_name=d.name,
                    kind="fallback_to_last_updated",
                    detail="No parseable Status Process History; using Deal Stage Last Updated At",
                )
            )
    return out


def quarters_for_report(current: Quarter) -> list[Quarter]:
    """Q1-22 through current."""
    return quarters_between(Quarter(2022, 1), current)


def years_for_report(current: Quarter) -> list[int]:
    return list(range(2022, current.year + 1))


def build_report(deals: list[Deal], current: Quarter) -> dict[str, TableData]:
    quarters = quarters_for_report(current)
    years = years_for_report(current)
    tables: dict[str, TableData] = {}

    tables["quarterly_breakdown"] = quarterly_breakdown.build(deals, quarters)
    tables["yearly_breakdown"] = yearly_breakdown.build(deals, years)
    tables["funnel_snapshot_quarterly"] = funnel_snapshot.build_quarterly(deals, quarters)
    tables["funnel_snapshot_yearly"] = funnel_snapshot.build_yearly(deals, years)
    tables["passing_reasons_quarterly"] = passing_reasons.build_quarterly(deals, quarters)
    tables["passing_reasons_yearly"] = passing_reasons.build_yearly(deals, years)
    tables["investment_stage_quarterly"] = investment_stage.build_quarterly(deals, quarters)
    tables["investment_stage_yearly"] = investment_stage.build_yearly(deals, years)
    tables["funnel_x_stage_quarterly"] = funnel_x_stage.build_quarterly(deals, quarters)
    tables["funnel_x_stage_yearly"] = funnel_x_stage.build_yearly(deals, years)
    tables["source_breakdown_quarterly"] = source_breakdown.build_quarterly(deals, quarters)
    tables["source_breakdown_yearly"] = source_breakdown.build_yearly(deals, years)
    tables["funnel_x_source_quarterly"] = funnel_x_source.build_quarterly(deals, quarters)
    tables["funnel_x_source_yearly"] = funnel_x_source.build_yearly(deals, years)
    tables["geography_noteworthy_quarterly"] = geography_noteworthy.build_quarterly(deals, quarters)
    tables["source_noteworthy_quarterly"] = source_noteworthy.build_quarterly(deals, quarters)
    tables["source_noteworthy_yearly"] = source_noteworthy.build_yearly(deals, years)
    tables["re_engagements_quarterly"] = re_engagements.build_quarterly(deals, quarters)
    tables["beco_target_quarterly"] = beco_target.build_quarterly(deals, quarters)
    tables["off_target_deals"] = off_target.build_quarterly(deals, quarters)
    return tables
