from __future__ import annotations

from deal_report.mappings import (
    map_geography,
    map_investment_stage,
    map_source,
    reason_label_for_sheet,
)


def test_source_mapping_known():
    assert map_source("Accelerator") == "Accelerators"
    assert map_source("Inbound") == "Inbound"
    assert map_source("Referral") == "Referrals"
    assert map_source("Linkedin") == "LinkedIn"
    assert map_source("LinkedIn") == "LinkedIn"
    assert map_source("Demo Day") == "Demo Day"
    assert map_source("VC Pitch Day") == "Demo Day"


def test_source_mapping_others_default():
    assert map_source("Word-of-Mouth") == "Others"
    assert map_source("BECO Website") == "Others"
    assert map_source("Some new value not in map") == "Others"
    assert map_source(None) == "Others"
    assert map_source("") == "Others"


def test_geo_mapping_known_buckets():
    assert map_geography("United Arab Emirates") == "UAE"
    assert map_geography("UAE - Dubai") == "UAE"
    assert map_geography("UAE - Other") == "UAE"
    assert map_geography("Saudi Arabia") == "KSA"
    assert map_geography("KSA - Riyadh") == "KSA"
    assert map_geography("Egypt") == "Egypt"
    assert map_geography("United States") == "US"


def test_geo_mapping_others_default():
    assert map_geography("Pakistan") == "Others"
    assert map_geography(None) == "Others"


def test_investment_stage_mapping():
    assert map_investment_stage("Pre-Seed") == "Pre-Seed"
    assert map_investment_stage("PreSeed") == "Pre-Seed"
    assert map_investment_stage("Seed") == "Seed"
    assert map_investment_stage("Pre-Series A") == "Pre-Series A"
    assert map_investment_stage("Series A") == "Series A"
    assert map_investment_stage(None) is None
    assert map_investment_stage("Series B") is None  # not in funnel


def test_reason_label_rewrites():
    assert reason_label_for_sheet("Moat") == "Moat (Defensibility)"
    assert reason_label_for_sheet("Stage/Timing") == "Stage / Timing"
    # Pass-through for everything else
    assert reason_label_for_sheet("Founding Team") == "Founding Team"
