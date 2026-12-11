"""The manager's pages (Module 5): plain HTML made by the server.

GET /manager           the inbox: every claim waiting for the manager, with its links
GET /approve?t=...     the confirm page; opening a link records nothing
POST /approve          the Confirm button; records the decision once

The logic is in approvals.py. Every value shown is HTML-escaped. These pages
have no sign-in because the server runs on 127.0.0.1 only; a real desk would
put them behind the company's sign-in.
"""

from html import escape

from fastapi import APIRouter, Form
from fastapi.responses import HTMLResponse

import approvals

router = APIRouter()

STYLE = """
body { font-family: system-ui, sans-serif; max-width: 46rem; margin: 2rem auto; padding: 0 1rem;
       color: #1d2433; background: #fafaf7; line-height: 1.5; }
h1 { font-size: 1.4rem; } h2 { font-size: 1.1rem; margin-bottom: 0.3rem; }
.claim { border: 1px solid #d7d9de; border-radius: 8px; padding: 0.8rem 1rem; margin: 1rem 0; background: #fff; }
.facts { margin: 0.3rem 0; } .failed { color: #8a3b12; }
.links a { display: inline-block; margin-right: 1rem; }
.notice { padding: 0.8rem 1rem; border-radius: 8px; background: #eef1f6; }
button { font-size: 1rem; padding: 0.5rem 1.4rem; border-radius: 6px; border: 1px solid #1d2433;
         background: #1d2433; color: #fff; cursor: pointer; }
"""

STATUS_CODES = {"invalid": 400, "expired": 410}


def _page(title: str, body: str, status_code: int = 200) -> HTMLResponse:
    html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{escape(title)}</title><style>{STYLE}</style></head>"
        f"<body><h1>{escape(title)}</h1>{body}</body></html>"
    )
    return HTMLResponse(html, status_code=status_code)


def _facts(claim: dict) -> str:
    amount = approvals._rupees(claim["amount"])
    failed = "".join(
        f"<li class=\"failed\">{escape(c['name'])}: failed ({escape(c['checked'])})</li>"
        for c in claim["failed_checks"]
    ) or "<li>No failed checks were stored.</li>"
    return (
        f"<h2>{escape(claim['claim_id'])}: {escape(claim['employee_name'])} ({escape(claim['employee_id'])})</h2>"
        f"<p class=\"facts\">{escape(claim['vendor'])}, {escape(claim['expense_date'])}, "
        f"{escape(amount)}, {escape(claim['category'])}</p>"
        f"<p>Why it needs your decision:</p><ul>{failed}</ul>"
    )


def _refused(outcome: str) -> HTMLResponse:
    message = approvals.result_message({"outcome": outcome})
    return _page("Link refused", f"<p class=\"notice\">{escape(message)}</p>", STATUS_CODES.get(outcome, 400))


@router.get("/manager", response_class=HTMLResponse)
def manager_inbox():
    claims = approvals.waiting_claims()
    if not claims:
        return _page("Claims waiting for your decision", "<p>No claims are waiting for your decision.</p>")
    items = []
    for claim in claims:
        if claim["links"]["expired"]:
            links = "<p class=\"links\">Links expired</p>"
        else:
            links = (
                f"<p class=\"links\"><a href=\"{escape(claim['links']['approve_link'])}\">Approve</a>"
                f"<a href=\"{escape(claim['links']['reject_link'])}\">Reject</a></p>"
            )
        items.append(f"<div class=\"claim\">{_facts(claim)}{links}</div>")
    intro = (f"<p>{len(claims)} claim(s) are waiting. Opening a link shows a confirm page; "
             "nothing is recorded until you press Confirm.</p>")
    return _page("Claims waiting for your decision", intro + "".join(items))


@router.get("/approve", response_class=HTMLResponse)
def confirm_page(t: str = ""):
    view = approvals.view_for_token(t)
    if view["outcome"] != "ok":
        return _refused(view["outcome"])
    claim = view["claim"]
    if not view["waiting"]:
        message = approvals.result_message({"outcome": "already", "status": claim["status"]})
        return _page("Decision already recorded",
                     f"<p class=\"notice\">{escape(message)}</p><div class=\"claim\">{_facts(claim)}</div>"
                     "<p><a href=\"/manager\">Back to the claims waiting for you</a></p>")
    label = "Approve" if view["decision"] == "approve" else "Reject"
    body = (
        f"<div class=\"claim\">{_facts(claim)}</div>"
        f"<p><strong>Decision: {label}</strong></p>"
        "<p>Nothing has been recorded yet. Press Confirm to record this decision.</p>"
        "<form method=\"post\" action=\"/approve\">"
        f"<input type=\"hidden\" name=\"t\" value=\"{escape(t)}\">"
        "<button type=\"submit\">Confirm</button></form>"
    )
    return _page(f"Confirm: {label} {claim['claim_id']}", body)


@router.post("/approve", response_class=HTMLResponse)
def confirm_decision(t: str = Form("")):
    result = approvals.decide(t)
    if result["outcome"] in STATUS_CODES:
        return _refused(result["outcome"])
    message = approvals.result_message(result)
    title = "Decision recorded" if result["outcome"] == "recorded" else "Decision already recorded"
    return _page(title, f"<p class=\"notice\">{escape(message)}</p>"
                        "<p><a href=\"/manager\">Back to the claims waiting for you</a></p>")
