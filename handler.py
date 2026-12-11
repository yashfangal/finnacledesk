"""The desk's message handler. Given: you don't need to change this file.

handle() is called by the chat page's server (main.py) and by ask.py. For each message it:
1. checks who is asking against data/employees.csv;
2. an attached receipt photo starts a claim (Module 4, receipt_flow.py);
3. asks guard.refusal_for() whether to refuse, before any AI call;
4. a reply to a waiting claim confirms, corrects or cancels it (Module 4);
5. otherwise runs agent.answer() with a fresh MCP connection (mcp_runtime.run_with_mcp);
6. adds the handbook citations and confidence from Module 2.
"""

import csv
import logging
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from langsmith import traceable

import agent
import guard
import receipt_flow
from mcp_runtime import run_with_mcp

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

PROJECT_FOLDER = Path(__file__).parent.absolute()
RULE_ID = re.compile(r"\b[A-Z]+-\d{3}\b")
FINANCE_TEAM_REPLY = "I couldn't answer that here. Please contact the Finance team."


def _employee(employee_id: str) -> dict | None:
    with open(PROJECT_FOLDER / "data" / "employees.csv", encoding="utf-8", newline="") as f:
        return next((row for row in csv.DictReader(f) if row["employee_id"] == employee_id), None)


def _refusal(title: str, reason: str) -> dict:
    """A refusal: one refusal step, no AI call and no tool call."""
    return {"reply": "", "steps": [{"kind": "refusal", "title": title, "detail": reason}],
            "refusal": {"title": title, "reason": reason}}


def _add_citations(response: dict, tool_results: list) -> None:
    """Module 2: show only the handbook rules the answer cites, and how sure the desk is.

    - The answer cites rules that the search found: those rules become the sources, and the
      confidence is "verified" if the best of them matches well (0.7 or more), else "partial".
    - The search ran but the answer cites none of its rules (for example an off-topic question):
      no sources, and the confidence is "unsure", which the page shows as "Not covered".
    """
    found = {}
    for result in tool_results:
        if result["name"] == "search_handbook" and isinstance(result["data"], list):
            for p in result["data"]:
                if p["rule_id"] not in found or p["score"] > found[p["rule_id"]]["score"]:
                    found[p["rule_id"]] = p
    if not found:
        return
    # A rule ID is invented only if no passage has it, as its own ID or in its text (FIN-001 mentions HR-017)
    known = set(found) | {i for p in found.values() for i in RULE_ID.findall(p["text"])}
    invented = sorted(set(RULE_ID.findall(response["reply"])) - known)
    if invented:  # the evals (Module 6) count these as hallucinations
        logger.warning("Rule IDs not in the passages: %s", ", ".join(invented))
    cited_ids = dict.fromkeys(i for i in RULE_ID.findall(response["reply"]) if i in found)
    cited = sorted((found[i] for i in cited_ids), key=lambda p: p["score"], reverse=True)
    if not cited:
        best = max(p["score"] for p in found.values())
        response["confidence"] = {"level": "unsure", "score": round(best, 2),
                                  "note": "The answer cites no handbook rule."}
        return
    response["citations"] = [{"id": p["rule_id"], "title": p["title"], "text": p["text"],
                              "source": p["source"], "score": round(p["score"], 2)} for p in cited]
    top = cited[0]["score"]
    response["confidence"] = {"level": "verified" if top >= 0.7 else "partial", "score": round(top, 2)}


def _trace_inputs(inputs: dict) -> dict:
    message, asker = inputs.get("message") or {}, inputs.get("asker") or {}
    return {"text": message.get("text", ""), "employee_id": asker.get("employee_id")}


@traceable(run_type="chain", name="finnacledesk_message", process_inputs=_trace_inputs)
def handle(message: dict, asker: dict) -> dict:
    """Answer one message. Returns reply, steps and usage, plus refusal or citations when they apply."""
    text = (message.get("text") or "").strip()
    if not text and not message.get("image"):
        return {"reply": "Please type your question.", "steps": [{"kind": "check", "title": "Empty message"}]}

    asker_id = asker.get("employee_id", "")
    employee = _employee(asker_id)
    if employee is None:
        return _refusal("Unknown employee", f"{asker_id} is not in the staff list.")

    if message.get("image"):  # Module 4: a receipt photo starts a claim
        return receipt_flow.handle_image(message, employee)

    refusal = guard.refusal_for(text, asker_id)
    if refusal:
        logger.info("Refused before any AI call: %s", refusal["title"])
        return _refusal(refusal["title"], refusal["reason"])

    waiting = receipt_flow.handle_waiting(text, employee)  # Module 4: confirm, correct or cancel
    if waiting is not None:
        return waiting

    start = time.time()
    try:
        result = run_with_mcp(lambda session: agent.answer(session, text, asker_id))
    except Exception as e:
        logger.error("The agent failed: %s", e, exc_info=True)
        return {"reply": "Sorry, something went wrong on my side. Please try again.",
                "steps": [{"kind": "check", "title": "Internal error"}]}

    response = {
        "reply": result.get("reply") or FINANCE_TEAM_REPLY,
        "steps": result.get("steps", []),
        "usage": {
            "ai_calls": result.get("ai_calls", 0),
            "input_tokens": result.get("input_tokens", 0),
            "output_tokens": result.get("output_tokens", 0),
            "total_tokens": result.get("total_tokens", 0),
            "seconds": round(time.time() - start, 2),
        },
    }
    _add_citations(response, result.get("tool_results", []))
    reminder = receipt_flow.reminder_for(asker_id)  # a claim still waiting for this employee
    if reminder:
        response["reply"] += f"\n\n{reminder}"
        response["choices"] = list(receipt_flow.CLAIM_CHOICES)
    return response
