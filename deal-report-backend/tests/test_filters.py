"""Vintage filter must drop Growth and blanks, keep Fund I-IV."""

from __future__ import annotations

from deal_report.filters import apply_vintage_filter
from tests.fixtures.factories import make_deal


def test_keeps_fund_i_to_iv():
    kept, excluded = apply_vintage_filter(
        [
            make_deal(id="a", vintage="Fund I"),
            make_deal(id="b", vintage="Fund II"),
            make_deal(id="c", vintage="Fund III"),
            make_deal(id="d", vintage="Fund IV"),
        ]
    )
    assert {d.id for d in kept} == {"a", "b", "c", "d"}
    assert excluded == []


def test_excludes_growth():
    kept, excluded = apply_vintage_filter(
        [make_deal(id="g", vintage="Growth"), make_deal(id="k", vintage="Fund III")]
    )
    assert [d.id for d in kept] == ["k"]
    assert len(excluded) == 1
    assert excluded[0]["reason"] == "Growth"


def test_excludes_blank_and_none():
    kept, excluded = apply_vintage_filter(
        [
            make_deal(id="x", vintage=None),
            make_deal(id="y", vintage=""),
            make_deal(id="z", vintage="Fund III"),
        ]
    )
    assert [d.id for d in kept] == ["z"]
    reasons = {e["reason"] for e in excluded}
    assert reasons == {"Blank Vintage"}


def test_no_growth_in_filtered_set_invariant():
    """If a Growth deal sneaks past, every metric is wrong. Lock it in."""
    deals = [make_deal(id="g", vintage="Growth", noteworthy=True)] + [
        make_deal(id=f"k{i}", vintage="Fund III") for i in range(10)
    ]
    kept, _ = apply_vintage_filter(deals)
    assert all(d.vintage != "Growth" for d in kept)
    assert all(d.vintage in {"Fund I", "Fund II", "Fund III", "Fund IV"} for d in kept)
