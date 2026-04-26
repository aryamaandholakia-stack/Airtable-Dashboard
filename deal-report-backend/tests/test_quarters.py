from __future__ import annotations

from datetime import UTC, datetime

from deal_report.quarters import DUBAI, Quarter, parse_iso, quarters_between


def test_quarter_boundaries_in_dubai():
    q = Quarter(2026, 1)
    assert q.start().tzinfo == DUBAI
    assert q.start().month == 1 and q.start().day == 1
    assert q.end().month == 3 and q.end().day == 31


def test_quarter_label_round_trip():
    assert Quarter.from_label("2026-Q1") == Quarter(2026, 1)
    assert Quarter(2024, 4).label == "2024-Q4"


def test_previous_and_year_ago():
    q = Quarter(2026, 1)
    assert q.previous() == Quarter(2025, 4)
    assert q.year_ago() == Quarter(2025, 1)


def test_contains_handles_utc_input():
    q = Quarter(2026, 1)
    # 2026-01-15 12:00 UTC == 2026-01-15 16:00 GST → inside Q1
    dt = datetime(2026, 1, 15, 12, tzinfo=UTC)
    assert q.contains(dt)
    # 2026-04-01 00:00 UTC == 2026-04-01 04:00 GST → outside Q1
    dt2 = datetime(2026, 4, 1, 0, tzinfo=UTC)
    assert not q.contains(dt2)


def test_quarters_between():
    qs = quarters_between(Quarter(2025, 3), Quarter(2026, 2))
    assert [q.label for q in qs] == ["2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2"]


def test_parse_iso_handles_z_suffix():
    dt = parse_iso("2026-01-14T10:30:00Z")
    assert dt is not None and dt.year == 2026 and dt.month == 1


def test_parse_iso_handles_none_and_invalid():
    assert parse_iso(None) is None
    assert parse_iso("nonsense") is None
