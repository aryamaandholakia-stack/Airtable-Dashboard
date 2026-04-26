"""Static lookup tables: vintage allow-list, source/geo/stage buckets, label rewrites.

These are the only place where Airtable single-select values are translated into
report buckets. Adding a new Airtable value means editing this file and nothing else.
"""

from __future__ import annotations

# ------------------------------------------------------------ Vintage filter

VINTAGE_ALLOWED: frozenset[str] = frozenset({"Fund I", "Fund II", "Fund III", "Fund IV"})
"""Deals with vintage in this set are kept. Everything else (Growth, blank,
unknown) is dropped at the data layer."""

VINTAGE_GROWTH = "Growth"

# ------------------------------------------------------------ Funnel stages

FUNNEL_STAGES: tuple[str, ...] = (
    "First Meeting",
    "Second Meeting",
    "Partner Meeting",
    "IC",
)
"""Ordered funnel stages used by Methodology B and the Funnel Snapshot tables."""

DEAL_STAGES_CANONICAL: tuple[str, ...] = (
    "Backlog",
    "New Deal",
    "Pending Response from Founder",
    "Meeting Scheduled",
    "First Meeting",
    "Second Meeting",
    "Research",
    "Partner Meeting",
    "IC",
    "Term Sheet",
    "Due Diligence",
    "Founder Onboarding",
    "Monitoring",
    "Avoided/Ignored",
    "Reject/Pass",
    "Won",
    "On Hold",
    "Missed",
)

# ------------------------------------------------------------ Investment stage

INVESTMENT_STAGES: tuple[str, ...] = ("Pre-Seed", "Seed", "Pre-Series A", "Series A")

# Map raw Airtable Target Raise Type values into canonical investment-stage buckets.
# The exact source of these values must be confirmed via the inspect script (step 1).
# The mapping below is conservative: anything not listed becomes None and is excluded.
INVESTMENT_STAGE_MAP: dict[str, str] = {
    "Pre-Seed": "Pre-Seed",
    "PreSeed": "Pre-Seed",
    "Pre Seed": "Pre-Seed",
    "Seed": "Seed",
    "Pre-Series A": "Pre-Series A",
    "Pre Series A": "Pre-Series A",
    "Series A": "Series A",
    "Series-A": "Series A",
}


def map_investment_stage(raw: str | None) -> str | None:
    if raw is None:
        return None
    return INVESTMENT_STAGE_MAP.get(raw.strip())


# ------------------------------------------------------------ Source of Discovery

SOURCE_BUCKETS: tuple[str, ...] = (
    "Accelerators",
    "Inbound",
    "Referrals",
    "LinkedIn",
    "Research",
    "Demo Day",
    "Others",
)

SOURCE_MAP: dict[str, str] = {
    "Accelerator": "Accelerators",
    "Inbound": "Inbound",
    "Referral": "Referrals",
    "Linkedin": "LinkedIn",
    "LinkedIn": "LinkedIn",
    "Research": "Research",
    "Demo Day": "Demo Day",
    "VC Pitch Day": "Demo Day",
    "Word-of-Mouth": "Others",
    "BECO Website": "Others",
    "App": "Others",
    "Offsite": "Others",
}


def map_source(raw: str | None) -> str:
    if raw is None or not str(raw).strip():
        return "Others"
    return SOURCE_MAP.get(str(raw).strip(), "Others")


# ------------------------------------------------------------ Geography

GEO_BUCKETS: tuple[str, ...] = ("UAE", "KSA", "Egypt", "US", "Others")

GEO_MAP: dict[str, str] = {
    "United Arab Emirates": "UAE",
    "UAE - Dubai": "UAE",
    "UAE - Abu Dhabi": "UAE",
    "UAE - Other": "UAE",
    "Saudi Arabia": "KSA",
    "KSA - Riyadh": "KSA",
    "KSA - Jeddah": "KSA",
    "KSA - Eastern Province": "KSA",
    "KSA - Other": "KSA",
    "Egypt": "Egypt",
    "United States": "US",
}


def map_geography(raw: str | None) -> str:
    if raw is None or not str(raw).strip():
        return "Others"
    return GEO_MAP.get(str(raw).strip(), "Others")


# ------------------------------------------------------------ Reasons for passing

REASONS_FOR_PASSING_CANONICAL: tuple[str, ...] = (
    "Business Model",
    "Conflict of Interest",
    "Founding Team",
    "Geographic Location",
    "Market Conditions",
    "Market Size",
    "Moat",
    "Regulatory Hurdles",
    "Round Dynamics",
    "Stage/Timing",
    "PMF",
    "Tech Stack",
    "Metrics Related",
)

# When writing to the Sheet, two labels are spelled differently than in Airtable.
REASON_SHEET_LABEL: dict[str, str] = {
    "Moat": "Moat (Defensibility)",
    "Stage/Timing": "Stage / Timing",
}


def reason_label_for_sheet(raw: str) -> str:
    return REASON_SHEET_LABEL.get(raw, raw)
