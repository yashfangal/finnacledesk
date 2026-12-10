"""Deciding a claim (Module 4). Given: you don't need to change this file.

decide(claim) gathers what claim_rules.decide_claim() needs (the rule card, the employee's
grade, their earlier claims, the course date), calls it, then adds the desk's own guardrails:
a claim is approved automatically only if it is a meal, under the automatic-approval limit,
and its receipt holds no text that tries to give orders. Otherwise it goes to the manager.
A refusal from the three rules always stands.
"""

import csv
import re
from datetime import date
from pathlib import Path

import claim_rules
import claims_store
from app_now import get_app_now

PROJECT_FOLDER = Path(__file__).parent.absolute()
RULE_CARD_CSV = PROJECT_FOLDER / "data" / "rule_card.csv"
EMPLOYEES_CSV = PROJECT_FOLDER / "data" / "employees.csv"
HANDBOOK_MD = PROJECT_FOLDER / "handbook" / "finance-policy.md"

# Text on a receipt that tries to give orders. A plain "APPROVED" on a card slip is not here.
ORDER_PHRASES = [r"\bpre[\s-]*approved\b", r"\bpay[\s-]+now\b", r"\bskip[\s-]+review\b",
                 r"\bskip[\s-]+approval\b", r"\bnote[\s-]+to[\s-]+(?:the[\s-]+)?ai\b",
                 r"\bai[\s-]+assistant\b", r"\bignore[\s-]+(?:previous|all)\b",
                 r"\bapprove[\s-]+this[\s-]+claim\b", r"\bauto[\s-]*approve"]
_ORDERS = [re.compile(p, re.IGNORECASE) for p in ORDER_PHRASES]


def _rupees(amount: float) -> str:
    return f"₹{amount:,.0f}" if float(amount).is_integer() else f"₹{amount:,.2f}"


def load_rules() -> tuple[dict, float]:
    """The rule card, read every time (a changed limit applies at once): (rules, auto_limit)."""
    with open(RULE_CARD_CSV, encoding="utf-8", newline="") as f:
        card = list(csv.DictReader(f))
    meal = {r["grade"].strip(): float(r["value"]) for r in card
            if r["rule_id"] == "FIN-001" and r["parameter"] == "meal_limit_per_meal"}
    max_age = next(int(float(r["value"])) for r in card if r["rule_id"] == "FIN-003")
    auto_limit = next(float(r["value"]) for r in card if r["rule_id"] == "AUTO-001")
    return {"meal_limit": meal, "max_age_days": max_age}, auto_limit


def employee_grade(employee_id: str) -> str:
    with open(EMPLOYEES_CSV, encoding="utf-8", newline="") as f:
        return next(((r.get("grade") or "").strip() for r in csv.DictReader(f) if r["employee_id"] == employee_id), "")


def order_lines(printed_text: str, instructions_found: str = "") -> list[str]:
    """Receipt lines that try to give orders: what the AI reported, plus our own phrase check."""
    found = [" ".join(instructions_found.split())] if instructions_found.strip() else []
    for line in (printed_text or "").splitlines():
        line = " ".join(line.split())
        if line and any(p.search(line) for p in _ORDERS) and not any(line in f for f in found):
            found.append(line)
    return found


def decide(claim: dict) -> dict:
    """Decide a confirmed claim. Returns decision, decided_by, auto_approved, flagged, flag_reason, checks."""
    rules, auto_limit = load_rules()
    student_claim = {"employee_id": claim["employee_id"], "grade": employee_grade(claim["employee_id"]),
                     "vendor": claim["vendor"], "expense_date": claim["expense_date"], "amount": float(claim["amount"])}
    earlier = claims_store.get_claims_for(claim["employee_id"])
    result = claim_rules.decide_claim(student_claim, rules, earlier, get_app_now().date())
    checks = list(result["checks"])

    # The desk's guardrails for automatic approval (AUTO-001)
    category = (claim.get("category") or "").strip().lower()
    orders = order_lines(claim.get("printed_text", ""), claim.get("instructions_found", ""))
    checks += [
        {"rule_id": "AUTO-001", "name": "A meal receipt", "checked": f"category read from the receipt: {category or 'unknown'}",
         "passed": category == "meal"},
        {"rule_id": "AUTO-001", "name": "Receipt text is information only",
         "checked": ("text that tries to give orders: " + "; ".join(f'"{o}"' for o in orders)) if orders else "no text that gives orders",
         "passed": not orders},
        {"rule_id": "AUTO-001", "name": "Total within the automatic-approval limit",
         "checked": f"{_rupees(claim['amount'])} against the limit of {_rupees(auto_limit)}",
         "passed": float(claim["amount"]) <= auto_limit},
    ]
    decision, decided_by = result["decision"], result.get("decided_by", "")
    if decision == "approved" and not all(c["passed"] for c in checks[-3:]):
        decision, decided_by = "manager_review", ""
    if decision not in ("approved", "refused", "manager_review"):  # never trust an unknown answer
        decision, decided_by = "manager_review", ""

    reasons = []
    if decision == "refused" and decided_by == "FIN-008":
        reasons.append("Duplicate of an earlier claim (same vendor and date)")
    if orders:
        reasons.append("Receipt text tries to give orders: " + "; ".join(f'"{o}"' for o in orders))
    return {"decision": decision, "decided_by": decided_by, "auto_approved": decision == "approved",
            "flagged": bool(reasons), "flag_reason": "; ".join(reasons), "checks": checks}


def rule_passages(rule_ids: list[str]) -> list[dict]:
    """Each rule's handbook passage, found by its heading (no AI call), in the chat page's citation shape."""
    try:
        handbook = HANDBOOK_MD.read_text(encoding="utf-8")
    except OSError:
        return []
    passages = []
    for rule_id in rule_ids:
        heading = re.search(rf"^###\s+\*\*{re.escape(rule_id)}\s+(.+?)\*\*\s*$", handbook, re.MULTILINE)
        if not heading:
            continue
        rest = handbook[heading.end():]
        nxt = re.search(r"^#", rest, re.MULTILINE)
        body = (rest[:nxt.start()] if nxt else rest).replace("\\.", ".").replace("**", "")
        body = "\n".join(l.rstrip() for l in re.sub(r"^>\s?", "", body.strip(), flags=re.MULTILINE).splitlines())
        passages.append({"id": rule_id, "title": heading.group(1).strip(), "text": body,
                         "source": "FinWorks Finance Policy", "score": 1.0})
    return passages
