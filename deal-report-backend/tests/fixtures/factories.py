"""Tiny factory for synthetic Deal records used by the test suite."""

from __future__ import annotations

from datetime import UTC, datetime

from deal_report.models import Deal, StageTransition


def make_deal(
    id: str = "rec1",
    name: str = "Acme",
    vintage: str | None = "Fund III",
    quarter_seen: str | None = "2026-Q1",
    created_at: datetime | None = None,
    deal_stage: str | None = "First Meeting",
    deal_stage_last_updated_at: datetime | None = None,
    status_history_raw: str | None = None,
    noteworthy: bool = False,
    reasons: list[str] | None = None,
    source: str | None = "Inbound",
    location: str | None = "United Arab Emirates",
    target_raise_type: str | None = "Seed",
    target_valuation: float | None = None,
    revenue: float | None = None,
    transitions: list[StageTransition] | None = None,
) -> Deal:
    return Deal(
        id=id,
        name=name,
        vintage=vintage,
        quarter_seen_raw=quarter_seen,
        created_at=created_at or datetime(2026, 1, 15, 10, tzinfo=UTC),
        deal_stage=deal_stage,
        deal_stage_last_updated_at=deal_stage_last_updated_at,
        status_history_raw=status_history_raw,
        noteworthy=noteworthy,
        noteworthy_updated_at=None,
        reasons_for_passing=reasons or [],
        pass_date=None,
        source_of_discovery_raw=source,
        location_raw=location,
        target_raise_type=target_raise_type,
        funding_type=None,
        last_funding_type=None,
        target_valuation=target_valuation,
        current_valuation=None,
        revenue=revenue,
        transitions=transitions or [],
    )
