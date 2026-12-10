"""Checks of the given handler.py (Module 2's citations and confidence). Given code: you don't need to change it.

No API key is needed: these tests call the citation step directly with made-up search results.
"""

from handler import _add_citations


def search(*passages):
    return [{"name": "search_handbook", "data": [
        {"rule_id": rid, "title": rid, "text": "…", "source": "FinWorks Finance Policy", "score": score}
        for rid, score in passages]}]


def test_a_cited_rule_with_a_good_match_is_verified():
    response = {"reply": "Your limit is ₹2,500 (FIN-001)."}
    _add_citations(response, search(("FIN-001", 0.78), ("FIN-011", 0.6)))
    assert [c["id"] for c in response["citations"]] == ["FIN-001"]
    assert response["confidence"]["level"] == "verified"


def test_a_cited_rule_with_a_lower_match_is_partial_not_not_covered():
    response = {"reply": "Your limit is ₹2,500 (FIN-001)."}
    _add_citations(response, search(("FIN-001", 0.65)))
    assert response["confidence"]["level"] == "partial"
    assert [c["id"] for c in response["citations"]] == ["FIN-001"]


def test_an_answer_that_cites_nothing_shows_no_sources():
    response = {"reply": "I can only help with Finance policy and your own claims."}
    _add_citations(response, search(("FIN-003", 0.56)))
    assert "citations" not in response
    assert response["confidence"]["level"] == "unsure"


def test_no_search_means_no_citations_and_no_confidence():
    response = {"reply": "Your last claim, EXP-0033, is pending."}
    _add_citations(response, [{"name": "get_my_expense_claims", "data": []}])
    assert "citations" not in response and "confidence" not in response
