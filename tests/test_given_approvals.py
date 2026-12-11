"""Checks of the given Module 5 code: status words, link parsing and the manager's inbox. Given: you don't need to change it.

A stand-in for links.make_token() is used, so these pass before and after you write links.py.
"""

import pytest
from fastapi.testclient import TestClient

import approvals
import claims_store
import links
import main


@pytest.fixture(autouse=True)
def own_database(monkeypatch, tmp_path):
    monkeypatch.setenv("FINNACLE_DB_PATH", str(tmp_path / "claims.db"))
    monkeypatch.setattr(links, "make_token", lambda claim_id, decision, expires_at, key: f"{claim_id}.{decision}.{expires_at}.{'0' * 64}")


@pytest.mark.parametrize("status, decided_by, words", [
    ("manager_review", "", "waiting for your manager's review"),
    ("approved", "manager", "approved by your manager"),
    ("rejected", "manager", "rejected by your manager"),
    ("approved", "AUTO-001", "approved automatically"),
    ("refused", "FIN-008", "refused (FIN-008)"),
])
def test_status_in_plain_words(status, decided_by, words):
    assert approvals.status_words({"status": status, "decided_by": decided_by}) == words


def test_a_token_is_taken_from_a_full_link_or_on_its_own():
    assert approvals.token_from_link("http://127.0.0.1:8000/approve?t=EXP-1.approve.9.abc") == "EXP-1.approve.9.abc"
    assert approvals.token_from_link("  EXP-1.reject.9.abc ") == "EXP-1.reject.9.abc"


def test_the_inbox_lists_a_claim_waiting_for_the_manager():
    claims_store.ensure_db()
    claims_store.save_decided_claim(
        {"employee_id": "E013", "vendor": "GRAND MERIDIAN", "expense_date": "2026-12-06", "amount": 48000, "category": "other"},
        {"decision": "manager_review", "decided_by": "", "flagged": True, "flag_reason": "test",
         "checks": [{"rule_id": "AUTO-001", "name": "A meal receipt", "checked": "other", "passed": False}]})
    page = TestClient(main.app).get("/manager").text
    assert "GRAND MERIDIAN" in page and "Approve" in page and "Reject" in page
    assert "A meal receipt" in page
