from __future__ import annotations

from deal_report.auth import domain_allowed, role_for
from deal_report.config import Settings


def test_role_writer_when_in_allow_list():
    s = Settings(writer_emails="aryamaan.dholakia@becocapital.com,abdulaziz@becocapital.com")
    assert role_for("aryamaan.dholakia@becocapital.com", s) == "writer"
    assert role_for("ABDULAZIZ@becocapital.com", s) == "writer"


def test_role_viewer_when_not_in_allow_list():
    s = Settings(writer_emails="aryamaan.dholakia@becocapital.com")
    assert role_for("alice@becocapital.com", s) == "viewer"


def test_domain_restriction():
    s = Settings(allowed_domain="becocapital.com")
    assert domain_allowed("alice@becocapital.com", s)
    assert not domain_allowed("alice@gmail.com", s)
    assert not domain_allowed("malformed", s)
