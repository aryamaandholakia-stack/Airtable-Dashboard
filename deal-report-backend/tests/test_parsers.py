"""Status Process History parser — five fabricated examples covering normal
transitions, multiple transitions in a quarter, re-engagements, and
blank/malformed input."""

from __future__ import annotations

from deal_report.parsers import parse_status_history


def test_blank_input_returns_empty():
    res = parse_status_history(None)
    assert res.transitions == []
    assert res.failures == []
    res = parse_status_history("")
    assert res.transitions == []


def test_arrow_format_with_iso_timestamp():
    raw = (
        "Backlog -> First Meeting (2026-01-14T10:30:00Z)\n"
        "First Meeting -> Second Meeting (2026-02-04T09:00:00Z)"
    )
    res = parse_status_history(raw)
    assert res.failures == []
    assert len(res.transitions) == 2
    assert res.transitions[0].from_stage == "Backlog"
    assert res.transitions[0].to_stage == "First Meeting"
    assert res.transitions[0].timestamp.year == 2026
    assert res.transitions[1].to_stage == "Second Meeting"


def test_pipe_separated_format():
    raw = "2026-01-14 10:30 | Backlog -> First Meeting"
    res = parse_status_history(raw)
    assert len(res.transitions) == 1
    assert res.transitions[0].from_stage == "Backlog"
    assert res.transitions[0].to_stage == "First Meeting"


def test_unicode_arrow_with_brackets():
    raw = (
        "[2026-01-14T10:30Z] Backlog → First Meeting; "
        "[2026-01-22T14:00Z] First Meeting → Second Meeting"
    )
    res = parse_status_history(raw)
    assert len(res.transitions) == 2
    assert res.transitions[0].to_stage == "First Meeting"
    assert res.transitions[1].to_stage == "Second Meeting"


def test_re_engagement_same_stage_twice():
    raw = (
        "Backlog -> First Meeting (2026-01-10T09:00:00Z)\n"
        "First Meeting -> On Hold (2026-01-20T09:00:00Z)\n"
        "On Hold -> First Meeting (2026-02-15T09:00:00Z)"
    )
    res = parse_status_history(raw)
    first_meetings = [t for t in res.transitions if t.to_stage == "First Meeting"]
    assert len(first_meetings) == 2


def test_json_blob_format():
    raw = (
        '[{"from":"Backlog","to":"First Meeting","at":"2026-01-14T10:30:00Z"},'
        '{"from":"First Meeting","to":"Second Meeting","at":"2026-02-04T09:00:00Z"}]'
    )
    res = parse_status_history(raw)
    assert res.failures == []
    assert len(res.transitions) == 2
    assert res.transitions[0].to_stage == "First Meeting"


def test_malformed_lines_become_failures_not_crashes():
    raw = "garbage with no arrow or timestamp\nBacklog -> First Meeting (2026-01-14T10:30:00Z)"
    res = parse_status_history(raw)
    assert len(res.transitions) == 1
    assert len(res.failures) == 1
    assert "garbage" in res.failures[0]


def test_transitions_returned_sorted_by_timestamp():
    raw = (
        "First Meeting -> Second Meeting (2026-02-04T09:00:00Z)\n"
        "Backlog -> First Meeting (2026-01-14T10:30:00Z)"
    )
    res = parse_status_history(raw)
    assert res.transitions[0].timestamp < res.transitions[1].timestamp
