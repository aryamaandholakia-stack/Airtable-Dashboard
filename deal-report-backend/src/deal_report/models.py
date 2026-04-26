"""Internal data shapes. Airtable records get normalised into Deal objects so
every downstream module sees a single, typed structure."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class StageTransition:
    from_stage: str | None
    to_stage: str
    timestamp: datetime
    used_fallback: bool = False


@dataclass
class Deal:
    id: str
    name: str
    vintage: str | None
    quarter_seen_raw: str | None  # e.g. "2026-Q1" or None
    created_at: datetime | None
    deal_stage: str | None
    deal_stage_last_updated_at: datetime | None
    status_history_raw: str | None
    noteworthy: bool
    noteworthy_updated_at: datetime | None
    reasons_for_passing: list[str]
    pass_date: datetime | None
    source_of_discovery_raw: str | None
    location_raw: str | None
    target_raise_type: str | None
    funding_type: str | None
    last_funding_type: str | None
    target_valuation: float | None
    current_valuation: float | None
    revenue: float | None
    transitions: list[StageTransition] = field(default_factory=list)


@dataclass
class FetchSummary:
    total_fetched: int
    total_included: int
    excluded_growth: int
    excluded_blank_vintage: int
    excluded_records: list[dict]  # [{id, name, quarter_seen, reason}]
    fetched_at: datetime
    cache_hit: bool


@dataclass
class DiagnosticEntry:
    deal_id: str
    deal_name: str
    kind: str  # "parse_failure" | "fallback_to_last_updated" | "blank_quarter_seen" | ...
    detail: str
