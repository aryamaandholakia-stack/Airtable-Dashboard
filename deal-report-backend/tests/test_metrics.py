"""Methodology A vs B distinction is the single most important behavioural test
in this codebase."""

from __future__ import annotations

from datetime import UTC, datetime

from deal_report.metrics import (
    count_transitions_into_stage,
    deals_in_quarter,
    funnel_counts_for_quarter,
    funnel_counts_for_year,
    hydrate_transitions,
)
from deal_report.quarters import Quarter
from tests.fixtures.factories import make_deal


def test_methodology_a_buckets_by_quarter_seen():
    deals = [
        make_deal(id="q1-2024", quarter_seen="2024-Q4"),
        make_deal(id="q1-2026", quarter_seen="2026-Q1"),
        make_deal(id="q2-2026", quarter_seen="2026-Q2"),
    ]
    in_q1_2026 = deals_in_quarter(deals, Quarter(2026, 1))
    assert {d.id for d in in_q1_2026} == {"q1-2026"}


def test_methodology_a_falls_back_to_created_at():
    d = make_deal(
        id="x",
        quarter_seen=None,
        created_at=datetime(2026, 2, 5, tzinfo=UTC),
    )
    assert {x.id for x in deals_in_quarter([d], Quarter(2026, 1))} == {"x"}


def test_methodology_b_counts_transitions_in_target_quarter_regardless_of_seen():
    """The whole point: a deal seen in Q4-2024 that progressed to Second Meeting
    in Q1-2026 contributes to Methodology A's 2024-Q4 count and to Methodology
    B's 2026-Q1 count."""
    raw = (
        "Backlog -> First Meeting (2024-11-10T09:00:00Z)\n"
        "First Meeting -> Second Meeting (2026-02-10T09:00:00Z)"
    )
    d = make_deal(id="legacy", quarter_seen="2024-Q4", status_history_raw=raw)
    hydrate_transitions([d])

    # Methodology A — bucketed in 2024-Q4
    assert {x.id for x in deals_in_quarter([d], Quarter(2024, 4))} == {"legacy"}
    assert {x.id for x in deals_in_quarter([d], Quarter(2026, 1))} == set()

    # Methodology B — Second Meeting in 2026-Q1
    fc_q1_2026 = count_transitions_into_stage([d], "Second Meeting", Quarter(2026, 1))
    assert fc_q1_2026.deal_count == 1
    fc_q4_2024 = count_transitions_into_stage([d], "Second Meeting", Quarter(2024, 4))
    assert fc_q4_2024.deal_count == 0


def test_methodology_b_dedupes_within_quarter_and_counts_re_engagements():
    raw = (
        "Backlog -> First Meeting (2026-01-05T09:00:00Z)\n"
        "First Meeting -> On Hold (2026-01-15T09:00:00Z)\n"
        "On Hold -> First Meeting (2026-02-15T09:00:00Z)"
    )
    d = make_deal(id="bouncy", status_history_raw=raw)
    hydrate_transitions([d])
    fc = count_transitions_into_stage([d], "First Meeting", Quarter(2026, 1))
    assert fc.deal_count == 1, "deal counted once even though it hit First Meeting twice"
    assert fc.re_engagements == 1


def test_methodology_b_fallback_when_history_blank_but_stage_matches():
    d = make_deal(
        id="legacy",
        status_history_raw=None,
        deal_stage="First Meeting",
        deal_stage_last_updated_at=datetime(2026, 2, 10, tzinfo=UTC),
    )
    hydrate_transitions([d])
    fc = count_transitions_into_stage([d], "First Meeting", Quarter(2026, 1))
    assert fc.deal_count == 1
    assert d.id in fc.deal_ids_with_fallback


def test_yearly_funnel_dedupes_across_quarters():
    """If a deal hits First Meeting in Q1 and again in Q2, the year count is 1
    and re_engagements is 1."""
    raw = (
        "Backlog -> First Meeting (2026-01-10T09:00:00Z)\n"
        "First Meeting -> On Hold (2026-01-20T09:00:00Z)\n"
        "On Hold -> First Meeting (2026-04-15T09:00:00Z)"
    )
    d = make_deal(id="crossquarter", status_history_raw=raw)
    hydrate_transitions([d])
    yearly = funnel_counts_for_year([d], 2026)
    fm = yearly["First Meeting"]
    assert fm.deal_count == 1
    assert fm.re_engagements >= 1


def test_funnel_only_noteworthy_filters():
    raw = "Backlog -> First Meeting (2026-01-10T09:00:00Z)"
    nw = make_deal(id="nw", noteworthy=True, status_history_raw=raw)
    plain = make_deal(id="p", noteworthy=False, status_history_raw=raw)
    hydrate_transitions([nw, plain])
    fc_all = funnel_counts_for_quarter([nw, plain], Quarter(2026, 1))
    fc_nw = funnel_counts_for_quarter([nw, plain], Quarter(2026, 1), only_noteworthy=True)
    assert fc_all["First Meeting"].deal_count == 2
    assert fc_nw["First Meeting"].deal_count == 1
