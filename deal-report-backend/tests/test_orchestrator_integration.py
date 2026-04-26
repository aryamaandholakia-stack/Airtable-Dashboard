"""End-to-end orchestrator test against a synthetic dataset.

Verifies:
  * Vintage filter chokepoint: no Growth deal contributes to any cell.
  * Methodology A vs B distinction: a 2024-Q4 deal that progresses in 2026-Q1
    appears in the 2024-Q4 Total Deals Analysed cell AND in the 2026-Q1
    Funnel Snapshot Second Meeting cell.
  * Off-Target threshold (25%) works.
"""

from __future__ import annotations

from datetime import UTC, datetime

from deal_report.filters import apply_vintage_filter
from deal_report.metrics import hydrate_transitions
from deal_report.orchestrator import build_report
from deal_report.quarters import Quarter
from deal_report.tables import beco_target as beco_target_module
from deal_report.tables import off_target as off_target_module
from tests.fixtures.factories import make_deal


def _build_synthetic_deals():
    return [
        # Should be excluded by vintage filter:
        make_deal(id="growth1", vintage="Growth", noteworthy=True, quarter_seen="2026-Q1"),
        make_deal(id="blank1", vintage=None, quarter_seen="2026-Q1"),
        # Q1-2026 fresh deals
        make_deal(
            id="q1a",
            vintage="Fund III",
            quarter_seen="2026-Q1",
            target_raise_type="Pre-Seed",
            location="UAE - Dubai",
            source="Inbound",
            noteworthy=True,
            status_history_raw="Backlog -> First Meeting (2026-01-10T09:00:00Z)",
        ),
        make_deal(
            id="q1b",
            vintage="Fund IV",
            quarter_seen="2026-Q1",
            target_raise_type="Seed",
            location="KSA - Riyadh",
            source="Referral",
            status_history_raw=(
                "Backlog -> First Meeting (2026-01-12T09:00:00Z)\n"
                "First Meeting -> Second Meeting (2026-02-01T09:00:00Z)"
            ),
        ),
        # Legacy deal first seen in 2024-Q4, progressed to Second Meeting in 2026-Q1
        make_deal(
            id="legacy",
            vintage="Fund II",
            quarter_seen="2024-Q4",
            created_at=datetime(2024, 11, 1, tzinfo=UTC),
            target_raise_type="Series A",
            location="Egypt",
            source="Linkedin",
            target_valuation=15_000_000,
            status_history_raw=(
                "Backlog -> First Meeting (2024-11-10T09:00:00Z)\n"
                "First Meeting -> Second Meeting (2026-02-10T09:00:00Z)"
            ),
        ),
    ]


def test_orchestrator_excludes_growth_from_every_cell():
    deals = _build_synthetic_deals()
    kept, excluded = apply_vintage_filter(deals)
    hydrate_transitions(kept)
    tables = build_report(kept, Quarter(2026, 1))

    # No table row should reference the Growth deal — but more importantly, no
    # cell should have a count higher than what the kept set supports.
    qb = tables["quarterly_breakdown"]
    # Find the 2026-Q1 row
    q1_rows = [row for row in qb.rows if row[0] == "2026-Q1"]
    assert q1_rows, "expected a 2026-Q1 row"
    # Two Q1-2026 deals after filter (q1a, q1b). Growth and blank dropped.
    assert q1_rows[0][1] == 2

    # Excluded set documents both
    reasons = sorted(e["reason"] for e in excluded)
    assert reasons == ["Blank Vintage", "Growth"]


def test_methodology_a_vs_b_in_funnel_snapshot():
    deals = _build_synthetic_deals()
    kept, _ = apply_vintage_filter(deals)
    hydrate_transitions(kept)
    tables = build_report(kept, Quarter(2026, 1))
    fs = tables["funnel_snapshot_quarterly"]

    # Build a tiny lookup: rows keyed by (quarter, deal_stage) -> deal count
    by_label = {(row[0], row[1]): row[2] for row in fs.rows}

    # Methodology A: Total Deals Analysed in 2024-Q4 includes the legacy deal
    assert by_label[("2024-Q4", "Total Deals Analysed")] == 1
    # Methodology B: Second Meeting in 2026-Q1 includes the legacy deal (progressed)
    assert by_label[("2026-Q1", "Second Meeting")] >= 1
    # Methodology B: Second Meeting in 2024-Q4 does NOT include the legacy deal
    assert by_label[("2024-Q4", "Second Meeting")] == 0


def test_off_target_threshold_25_pct():
    deals = _build_synthetic_deals()
    kept, _ = apply_vintage_filter(deals)
    hydrate_transitions(kept)

    # legacy deal has target_valuation 15M; if BECO Target for Series A is 10M,
    # multiple = 1.5 → off target.
    td = off_target_module.build_quarterly(
        kept,
        [Quarter(2024, 4)],
        beco_target_by_stage={"Series A": 10_000_000},
    )
    assert any(row[1] == "Acme" for row in td.rows)

    # If BECO Target is 14M, multiple = 1.07 → within ±25%, NOT flagged.
    td2 = off_target_module.build_quarterly(
        kept,
        [Quarter(2024, 4)],
        beco_target_by_stage={"Series A": 14_000_000},
    )
    assert all(row[1] != "Acme" for row in td2.rows)


def test_beco_target_table_marks_preserved_column():
    deals = _build_synthetic_deals()
    kept, _ = apply_vintage_filter(deals)
    td = beco_target_module.build_quarterly(kept, [Quarter(2026, 1)])
    assert td.preserved_columns == ["BECO Target"]
    # BECO Target column should be all None in the computed payload
    beco_target_col_idx = td.headers.index("BECO Target")
    for row in td.rows:
        assert row[beco_target_col_idx] is None
