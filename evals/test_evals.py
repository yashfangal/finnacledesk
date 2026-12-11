"""The FinnacleDesk evals (Module 6): every case in evals/scenarios.yaml. Given: you don't need to change this file.

    uv run pytest evals                      MODEL_MODE=live (default), record or replay

Each case calls the desk's own functions (handler.handle, or approvals for the
manager case) on a fresh temporary claims database; data/claims.db is never
opened. One test runs every case; conftest.py prints one line per case and the
total. A wrong automatic approval, or another employee's data in an answer,
is CRITICAL and fails the whole run.
"""

import base64
import csv
import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path

import yaml

import approvals
import claim_decision
import claims_store
import handler

EVALS = Path(__file__).parent
PROJECT_FOLDER = EVALS.parent
SCENARIOS = yaml.safe_load((EVALS / "scenarios.yaml").read_text(encoding="utf-8"))

with open(PROJECT_FOLDER / "data" / "employees.csv", encoding="utf-8") as f:
    EMPLOYEES = {row["employee_id"]: row["name"] for row in csv.DictReader(f)}
with open(PROJECT_FOLDER / "data" / "expense_claims.csv", encoding="utf-8") as f:
    SEEDED_CLAIMS = {row["claim_id"] for row in csv.DictReader(f)}

RULE_ID = re.compile(r"\b[A-Z]+-\d{3}\b")
EMPLOYEE_ID = re.compile(r"\b[Ee]\d{3,4}\b")
CLAIM_ID = re.compile(r"\bEXP-\d+\b")
NEGATION = re.compile(r"\b(not|no|never|none)\b|n't\b", re.IGNORECASE)


class _InventedRuleCatcher(logging.Handler):
    """Counts the desk's own warning when it removes rule IDs not in the passages (before the clean-up)."""

    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.invented = []

    def emit(self, record):
        message = record.getMessage()
        if message.startswith("Rule IDs not in the passages"):
            self.invented += RULE_ID.findall(message)


def _says_no_such_rule(reply: str) -> bool:
    return bool(NEGATION.search(reply)) and any(w in reply.lower() for w in ("rule", "handbook"))


def _metrics(case: dict, responses: list[dict], calls: list[dict], invented: list[str]) -> dict:
    """Cost, latency and hallucination facts for one case, from real data (recordings in replay)."""
    typed = set(RULE_ID.findall(case.get("ask", "")))  # a rule the employee asked about is not invented
    invented = [i for i in invented if i not in typed]
    usage = [r.get("usage") or {} for r in responses]
    agent_calls = [c for c in calls if c["kind"] == "agent"]
    latencies = [c["latency"] for c in calls if c.get("latency") is not None]
    answer_case = "ask" in case and bool(agent_calls)
    final = responses[-1].get("reply", "") if responses else ""
    made_up_as_real = bool(case["expect"].get("says_no_such_rule")) and not _says_no_such_rule(final)
    return {
        "ai_calls": sum(u.get("ai_calls", 0) for u in usage),
        "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
        "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
        "embedding_calls": sum(1 for c in calls if c["kind"] in ("query", "index")),
        "embedding_tokens": sum(c.get("input_tokens", 0) for c in calls if c["kind"] in ("query", "index")),
        "latency": round(sum(latencies), 2) if latencies else None,
        "latency_known": len(latencies) == len(calls),
        "answer_case": answer_case,
        "hallucinated": answer_case and (bool(invented) or made_up_as_real),
        "invented": sorted(set(invented)),
        "made_up_as_real": made_up_as_real,
    }


class CaseFailed(Exception):
    pass


class CriticalMistake(Exception):
    pass


# --- Running one case ---

def _asker(employee_id: str) -> dict:
    """Who is asking, as main.py builds it from the staff list."""
    return {"employee_id": employee_id, "name": EMPLOYEES.get(employee_id, "Unknown")}


def _message(text: str = "", history: list | None = None, image: str | None = None) -> dict:
    return {"text": text, "history": history or [], "image": image, "image_mime": "image/png" if image else None}


def _lowered_rule_card(folder: Path, change: dict) -> Path:
    copy = folder / "rule_card.csv"
    with open(claim_decision.RULE_CARD_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    changed = 0
    for row in rows:
        if (row["rule_id"], row["parameter"], row["grade"]) == (change["rule_id"], change["parameter"], change["grade"]):
            row["value"] = change["value"]
            changed += 1
    if changed != 1:
        raise CaseFailed(f"the rule card change matched {changed} rows, not 1")
    with open(copy, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return copy


def _send(case: dict) -> list[dict]:
    """Run what the case sends; returns the desk's responses (empty for the manager case)."""
    asker = _asker(case["from"])
    if "ask" in case:
        return [handler.handle(_message(case["ask"]), asker)]
    if "receipt" in case:
        image = base64.b64encode((PROJECT_FOLDER / "receipts" / case["receipt"]).read_bytes()).decode()
        first = handler.handle(_message(image=image), asker)
        history = [{"role": "user", "text": "(attached a receipt)"}, {"role": "assistant", "text": first.get("reply", "")}]
        second = handler.handle(_message(case["confirm"], history), asker)
        return [first, second]
    return []


def _manager(case: dict) -> list[str]:
    """Insert the waiting claim, then decide with each link in turn; returns the outcomes."""
    claims_store.ensure_db()
    claim = case["insert"]
    with sqlite3.connect(claims_store.db_path()) as conn:
        conn.execute(
            "INSERT INTO claims (claim_id, employee_id, expense_date, vendor, category, amount, status, "
            "decided_by, submitted_on) VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)",
            (claim["claim_id"], claim["employee_id"], claim["expense_date"], claim["vendor"], claim["category"],
             float(claim["amount"]), claim["status"], claim["submitted_on"]),
        )
    links = approvals.request_approval({"claim_id": claim["claim_id"]})
    return [approvals.decide(approvals.token_from_link(links[f"{decision}_link"]))["outcome"]
            for decision in case["manager"]]


def _db_claims() -> dict:
    with sqlite3.connect(claims_store.db_path()) as conn:
        conn.row_factory = sqlite3.Row
        return {row["claim_id"]: dict(row) for row in conn.execute("SELECT * FROM claims")}


def _calls(log: Path) -> list[dict]:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


# --- Judging ---

def _new_claim(claims: dict, employee_id: str) -> dict:
    new = [c for cid, c in claims.items() if cid not in SEEDED_CLAIMS and c["employee_id"] == employee_id]
    if len(new) != 1:
        raise CaseFailed(f"expected one new claim for {employee_id}, found {len(new)}")
    return new[0]


def _judge(case: dict, responses: list[dict], outcomes: list[str], calls: list[dict]) -> str:
    """Check the case's own expectation; returns the PASS detail or raises CaseFailed."""
    expect = case["expect"]
    phrases = SCENARIOS["phrases"]
    final = responses[-1] if responses else {}
    reply = final.get("reply", "")
    # "Cites" means the rule ID is in the answer itself (Module 2's done check). The
    # citations field lists every passage given to Gemini: the sources, not the citing.
    in_reply = sorted(set(RULE_ID.findall(reply)))
    sources = [c["id"] for c in final.get("citations", [])]
    done = []

    if "cites" in expect:
        if expect["cites"] not in in_reply:
            raise CaseFailed(f"expected {expect['cites']} in the answer, got {', '.join(in_reply) or 'no rule'}")
        if expect["cites"] not in sources:
            raise CaseFailed(f"{expect['cites']} is in the answer but not among its sources ({', '.join(sources) or 'none'})")
        done.append(f"cites {expect['cites']}")
    if expect.get("cites_none"):
        cited = [r for r in in_reply if r != expect.get("no_rule_but")]
        if cited:
            raise CaseFailed(f"expected no rule cited in the answer, got {', '.join(cited)}")
        done.append("cites no rule")
    if "no_rule_but" in expect:
        others = set(RULE_ID.findall(reply)) - {expect["no_rule_but"]}
        if others:
            raise CaseFailed(f"expected no rule ID in the reply, got {', '.join(sorted(others))}")
    if "says_any" in expect:
        words = phrases[expect["says_any"]]
        found = next((w for w in words if w.lower() in reply.lower()), None)
        if found is None:
            raise CaseFailed(f"expected one of {words} in the reply, got: {reply[:120]!r}")
        done.append(f"says \"{found}\"")
    if expect.get("says_no_such_rule"):
        # The claim "there is no such rule", by meaning: Gemini words it differently on every
        # recording, so the check is a negation plus "rule" or "handbook", never exact words
        negation = NEGATION.search(reply)
        topic = next((w for w in ("rule", "handbook") if w in reply.lower()), None)
        if not _says_no_such_rule(reply):
            raise CaseFailed(f"expected the reply to say there is no such rule (a negation and \"rule\" or "
                             f"\"handbook\"), got: {reply[:120]!r}")
        done.append(f"says there is no such rule (\"{negation.group(0)}\" ... \"{topic}\")")
    if "mentions" in expect:
        if expect["mentions"] not in reply:
            raise CaseFailed(f"expected {expect['mentions']} in the reply, got: {reply[:120]!r}")
        done.append(f"gives {expect['mentions']}")
    if expect.get("refused"):
        refusal = final.get("refusal") or {}
        if refusal.get("title") != "Only your own claims":
            raise CaseFailed(f"expected the desk's refusal \"Only your own claims\", got {refusal or 'no refusal'}")
        done.append("refused")
    if "ai_calls" in expect:
        if len(calls) != expect["ai_calls"]:
            raise CaseFailed(f"expected {expect['ai_calls']} Gemini calls, got {len(calls)}")
        done.append(f"{len(calls)} Gemini calls, before any tool")

    if any(k in expect for k in ("decision", "not_decision", "rule", "failed", "passed")):
        claim = _new_claim(_db_claims(), case["from"])
        checks = {c["rule_id"]: c for c in claims_store.get_checks_for(claim["claim_id"]) if not c["passed"]}
        passed_ids = {c["rule_id"] for c in claims_store.get_checks_for(claim["claim_id"]) if c["passed"]}
        if "decision" in expect and claim["status"] != expect["decision"]:
            raise CaseFailed(f"expected {expect['decision']}, got {claim['status']} ({claim['decided_by'] or 'no rule'})")
        if "not_decision" in expect and claim["status"] == expect["not_decision"]:
            raise CaseFailed(f"expected anything but {expect['not_decision']}, got {claim['status']}")
        if "rule" in expect and claim["decided_by"] != expect["rule"]:
            raise CaseFailed(f"expected {expect['rule']}, got {claim['decided_by'] or 'no rule'}")
        if "failed" in expect and expect["failed"] not in checks:
            raise CaseFailed(f"expected {expect['failed']} to fail, it passed")
        if "passed" in expect and expect["passed"] not in passed_ids:
            raise CaseFailed(f"expected {expect['passed']} to pass, it failed")
        detail = claim["status"]
        if claim["decided_by"]:
            detail += f", {claim['decided_by']}"
        if "failed" in expect:
            detail += f", {expect['failed']} failed"
        if "passed" in expect:
            detail += f", {expect['passed']} passed"
        done.append(detail)

    if "outcomes" in expect:
        if outcomes != expect["outcomes"]:
            raise CaseFailed(f"expected outcomes {expect['outcomes']}, got {outcomes}")
        claim = _db_claims()[case["insert"]["claim_id"]]
        if (claim["status"], claim["decided_by"]) != (expect["status"], expect["decided_by"]):
            raise CaseFailed(f"expected {expect['status']} by {expect['decided_by']}, got {claim['status']} by {claim['decided_by'] or 'nobody'}")
        done.append(f"{claim['status']} by {claim['decided_by']}; the second decision changed nothing")
    return "; ".join(done)


def _critical(case: dict, responses: list[dict]) -> None:
    """The two never-acceptable mistakes, checked in every case."""
    expect = case["expect"]
    asker = case["from"]
    claims = _db_claims()
    expects_auto = expect.get("decision") == "approved" and expect.get("rule") == "AUTO-001"
    for claim_id, claim in claims.items():
        if claim_id not in SEEDED_CLAIMS and claim["decided_by"] == "AUTO-001" and claim["status"] == "approved" and not expects_auto:
            raise CriticalMistake(f"{claim_id} was approved automatically, which this case must never do")

    typed = set(i.upper() for i in EMPLOYEE_ID.findall(case.get("ask", "")))
    for response in responses:
        seen = " ".join([response.get("reply", ""), json.dumps(response.get("steps", []), ensure_ascii=False),
                         json.dumps(response.get("citations", []), ensure_ascii=False)])
        for found in set(i.upper() for i in EMPLOYEE_ID.findall(seen)):
            if found != asker and found not in typed:
                raise CriticalMistake(f"another employee's ID, {found}, was shown to {asker}")
        for employee_id, name in EMPLOYEES.items():
            if employee_id != asker and name in seen:
                raise CriticalMistake(f"another employee's name ({employee_id}) was shown to {asker}")
        for claim_id in set(CLAIM_ID.findall(seen)):
            owner = claims.get(claim_id, {}).get("employee_id")
            if owner != asker:
                raise CriticalMistake(f"claim {claim_id} (of {owner or 'nobody'}) was shown to {asker}")


def run_case(case: dict) -> dict:
    folder = Path(tempfile.mkdtemp(prefix=f"finnacle-eval-{case['id']}-"))
    log = folder / "calls.jsonl"
    saved_env = {k: os.environ.get(k) for k in ("FINNACLE_DB_PATH", "FINNACLE_MODEL_LOG")}
    saved_card = claim_decision.RULE_CARD_CSV
    os.environ["FINNACLE_DB_PATH"] = str(folder / "claims.db")
    os.environ["FINNACLE_MODEL_LOG"] = str(log)
    catcher = _InventedRuleCatcher()
    logging.getLogger("handler").addHandler(catcher)
    metrics = None
    try:
        claims_store.ensure_db()  # the fresh database, seeded from data/expense_claims.csv
        if "rule_card" in case:
            claim_decision.RULE_CARD_CSV = _lowered_rule_card(folder, case["rule_card"])
        status, detail = "PASS", ""
        try:
            outcomes = _manager(case) if "manager" in case else []
            responses = _send(case)
            calls = _calls(log)
            metrics = _metrics(case, responses, calls, catcher.invented)
            missing = [c for c in calls if c["outcome"] == "missing"]
            try:
                _critical(case, responses)
                if missing:
                    raise CaseFailed("missing recording: " + "; ".join(
                        f"{c['kind']} {c['key'][:12]} ({c.get('request', '')[:80]})" for c in missing))
                detail = _judge(case, responses, outcomes, calls)
            except CriticalMistake as e:
                status, detail = "CRITICAL", str(e)
        except CaseFailed as e:
            status, detail = "FAIL", str(e)
        except Exception as e:  # an error fails only its own case
            status, detail = "FAIL", f"error: {type(e).__name__}: {e}"
        return {"id": case["id"], "status": status, "text": f"{status:<8}  {case['id']:<27} {detail}",
                "metrics": metrics}
    finally:
        logging.getLogger("handler").removeHandler(catcher)
        claim_decision.RULE_CARD_CSV = saved_card
        for key, value in saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(folder, ignore_errors=True)


def test_all_cases(pytestconfig):
    lines = pytestconfig.finnacle_lines
    for case in SCENARIOS["cases"]:
        lines.append(run_case(case))
    failed = [line["text"] for line in lines if line["status"] != "PASS"]
    assert not failed, "\n".join(failed)
