"""Receipts (Module 4): read a photo, keep the claim waiting, then confirm, correct or cancel.

Given: you don't need to change this file. The AI only reads the receipt (receipt_reader.py);
the decision is made in code (claim_decision.py, which calls your claim_rules.decide_claim()).
"""

import base64
import binascii
import logging
import re
import time
from datetime import date

import approvals
import claim_decision
import claims_store
import receipt_reader

logger = logging.getLogger(__name__)

ACCEPTED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
CONFIRM_WORDS = {"yes", "y", "yes, file it", "yes file it", "confirm", "file it"}
CANCEL_WORDS = {"cancel", "no", "no, cancel", "no cancel"}
CLAIM_CHOICES = ["Yes, file it", "Cancel"]

UNSUPPORTED_IMAGE_REPLY = "I can read receipt photos in PNG, JPEG or WebP. Please attach one of those."
READ_FAILED_REPLY = "I couldn't read the receipt just now. Please try again in a moment."
FILE_FAILED_REPLY = (
    "I couldn't file your claim just now. It is still waiting; "
    "please reply \"Yes, file it\" again in a moment."
)
CORRECTION_HELP = 'To correct a value, type it, for example "total 1240", "date 2026-12-07" or "vendor Cafe Aroma".'

_CORRECTION_START = re.compile(
    r"^\s*(?:please\s+)?(?:(?:change|correct|set|make)\s+)?(?:the\s+)?(total|amount|date|vendor)\b\s*"
    r"(?:is\b|should\s+be\b|=|:|to\b)?\s*(.*)$",
    re.IGNORECASE | re.DOTALL,
)
_CORRECTION_SPLIT = re.compile(r"\s*(?:,|;|\band\b)\s*(?=(?:the\s+)?(?:total|amount|date|vendor)\b)", re.IGNORECASE)
_AMOUNT = re.compile(r"(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d{1,2})?)\s*(?:rs\.?|inr|rupees)?\.?", re.IGNORECASE)
_ISO_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})\.?")


def _rupees(amount: float) -> str:
    return f"₹{amount:,.0f}" if float(amount).is_integer() else f"₹{amount:,.2f}"


def _strip_markup(text: str) -> str:
    """Text quoted from a receipt, without the characters the page would treat as markup.

    The chat page's Markdown renderer is a small subset (bold, lists, headings) with no
    backslash escapes, so escaping would print backslashes. Every * and ` is removed
    instead, leaving the words.
    """
    text = re.sub(r"[ \t]{2,}", " ", re.sub(r"[*`]", "", str(text)))
    return re.sub(r'"[ \t]*([^"]*?)[ \t]*"', r'"\1"', text).strip()  # no space just inside quotes


def _usage(ai_calls: int, start: float, tokens: dict | None = None) -> dict:
    tokens = tokens or {}
    return {
        "ai_calls": ai_calls,
        "input_tokens": tokens.get("input_tokens", 0),
        "output_tokens": tokens.get("output_tokens", 0),
        "total_tokens": tokens.get("total_tokens", 0),
        "seconds": round(time.time() - start, 2),
    }


def _valid_iso_date(value: str) -> bool:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _normalise_reply(text: str) -> str:
    """Lower case, spaces collapsed, quotes and ending . or ! removed."""
    text = re.sub(r"\s+", " ", (text or "").strip().strip('"').strip()).lower()
    return text.rstrip(".!").strip()


def _parse_corrections(text: str) -> tuple[dict, str]:
    """Corrections typed in plain words, read by code (BR-U5).

    Returns (fields, error): fields maps vendor, expense_date or amount to the
    new value; error is a format reminder for a malformed value. Both are
    empty when the message is not a correction.
    """
    if not _CORRECTION_START.match(text or ""):
        return {}, ""
    fields = {}
    for part in _CORRECTION_SPLIT.split(text.strip()):
        match = _CORRECTION_START.match(part)
        if not match:
            continue
        field, value = match.group(1).lower(), match.group(2).strip()
        if field in ("total", "amount"):
            amount = _AMOUNT.fullmatch(value)
            number = float(amount.group(1).replace(",", "")) if amount else 0
            if number <= 0:
                return {}, 'Please type the total as a number greater than 0, for example "total 1240".'
            fields["amount"] = number
        elif field == "date":
            iso = _ISO_DATE.fullmatch(value)
            if not iso or not _valid_iso_date(iso.group(1)):
                return {}, 'Please type the date as YYYY-MM-DD, for example "date 2026-12-07".'
            fields["expense_date"] = iso.group(1)
        else:
            vendor = value.strip().strip('"').rstrip(".").strip()
            if not vendor:
                return {}, 'Please type the vendor\'s name, for example "vendor Cafe Aroma".'
            fields["vendor"] = vendor
    return fields, ""


def _confirm_response(waiting: dict, steps: list, usage: dict) -> dict:
    reply = (
        "I read this receipt:\n\n"
        f"- **Vendor:** {_strip_markup(waiting['vendor'])}\n"
        f"- **Date:** {waiting['expense_date']}\n"
        f"- **Total:** {_rupees(waiting['amount'])}\n\n"
        "Please confirm these values. Choose **Yes, file it** to file the claim, or **Cancel**. "
        + CORRECTION_HELP
    )
    return {"reply": reply, "steps": steps, "usage": usage, "choices": list(CLAIM_CHOICES)}


def _claim_line(claim: dict) -> str:
    return f"{_strip_markup(claim['vendor'])}, {claim['expense_date']}, {_rupees(claim['amount'])}"


def _reminder(waiting: dict) -> str:
    return (f"You still have a receipt waiting: {_claim_line(waiting)}. "
            "Choose **Yes, file it**, correct a value, or **Cancel**.")


def _receipt_response(message: dict, employee: dict) -> dict:
    """An attached image: check it, read it, keep the claim waiting, ask to confirm."""
    start = time.time()
    employee_id = employee["employee_id"]
    mime = (message.get("image_mime") or "").strip().lower()
    if mime == "image/jpg":
        mime = "image/jpeg"
    if mime not in ACCEPTED_IMAGE_TYPES:
        return {"reply": UNSUPPORTED_IMAGE_REPLY,
                "steps": [{"kind": "refusal", "title": "Image type not supported", "detail": mime or "no type given"}],
                "usage": _usage(0, start)}
    try:
        image_bytes = base64.b64decode(message.get("image") or "", validate=True)
    except (binascii.Error, ValueError, TypeError):
        image_bytes = b""
    if not image_bytes:
        return {"reply": UNSUPPORTED_IMAGE_REPLY,
                "steps": [{"kind": "refusal", "title": "Image not readable", "detail": "The image data is not valid base64"}],
                "usage": _usage(0, start)}

    steps = [{"kind": "check", "title": "Checked the image type", "detail": mime}]
    read_start = time.time()
    try:
        reading = receipt_reader.read_receipt(image_bytes, mime)
    except receipt_reader.ReceiptReadError:
        steps.append({"kind": "ai", "title": "Read the receipt (Gemini, failed after 3 attempts)",
                      "seconds": round(time.time() - read_start, 2)})
        return {"reply": READ_FAILED_REPLY, "steps": steps, "usage": _usage(0, start)}
    tokens = reading.get("usage_metadata") or {}
    steps.append({"kind": "ai", "title": "Read the receipt (Gemini)",
                  "seconds": round(time.time() - read_start, 2), "tokens": tokens.get("total_tokens", 0)})

    vendor = (reading.get("vendor") or "").strip()
    expense_date = (reading.get("date") or "").strip()
    total = reading.get("total")
    missing = []
    if not vendor:
        missing.append("vendor")
    if not _valid_iso_date(expense_date):
        missing.append("date")
    if not isinstance(total, (int, float)) or total <= 0:
        missing.append("total")
    if missing:
        names = " and ".join(", ".join(f"the {m}" for m in missing).rsplit(", ", 1))
        steps.append({"kind": "check", "title": "Could not read the receipt", "detail": f"Missing: {', '.join(missing)}"})
        return {"reply": f"I couldn't read {names} on this receipt. Please send a clearer photo.",
                "steps": steps, "usage": _usage(1, start, tokens)}

    category = (reading.get("category") or "").strip().lower()
    waiting = {
        "vendor": vendor,
        "expense_date": expense_date,
        "amount": float(total),
        "category": category if category in ("meal", "other") else "other",
        "printed_text": reading.get("printed_text") or "",
        "instructions_found": (reading.get("instructions_found") or "").strip(),
    }
    try:
        claims_store.save_waiting_claim(employee_id, waiting)
    except Exception as e:
        logger.error(f"Could not keep the waiting claim: {e}", exc_info=True)
        return {"reply": "I read the receipt but couldn't keep it for your confirmation. Please try again in a moment.",
                "steps": steps, "usage": _usage(1, start, tokens)}
    steps.append({"kind": "check", "title": "Kept your claim waiting for confirmation"})
    return _confirm_response(waiting, steps, _usage(1, start, tokens))


def _decide_response(employee: dict, waiting: dict) -> dict:
    """The employee confirmed: decide in code (no AI call), store, and explain."""
    start = time.time()
    claim = {
        "employee_id": employee["employee_id"],
        "vendor": waiting["vendor"],
        "expense_date": waiting["expense_date"],
        "amount": float(waiting["amount"]),
        "category": waiting["category"],
        "confirmed": True,
        "instructions_found": waiting.get("instructions_found", ""),
        "printed_text": waiting.get("printed_text", ""),
    }
    try:
        result = claim_decision.decide(claim)
        claim_id = claims_store.save_decided_claim(claim, result)
    except Exception as e:
        logger.error(f"Could not decide or file the claim: {e}", exc_info=True)
        return {"reply": FILE_FAILED_REPLY,
                "steps": [{"kind": "check", "title": "Could not file the claim", "detail": "Nothing was written"}],
                "usage": _usage(0, start), "choices": list(CLAIM_CHOICES)}

    if result["decision"] == "approved":
        first = f"**Approved automatically (AUTO-001).** Claim {claim_id} is filed: {_claim_line(claim)}."
    elif result["decision"] == "refused":
        first = f"**Refused ({result['decided_by']}).** Claim {claim_id} is recorded as refused: {_claim_line(claim)}."
    else:
        first = (f"**Marked for your manager's review.** Claim {claim_id} is not refused, "
                 f"but it can't be approved automatically: {_claim_line(claim)}.")
        # Module 5: the manager's Approve and Reject links (never shown to the employee)
        try:
            approvals.request_approval({"claim_id": claim_id})
            first += " It is now waiting for your manager, who has an Approve link and a Reject link for it."
        except Exception as e:
            logger.error(f"Could not make the approval links for {claim_id}: {type(e).__name__}")
            first += " It is now waiting for your manager."
    lines = [first, ""]
    if result["flagged"]:
        lines += [f"**Flagged:** {_strip_markup(result['flag_reason'])}", ""]
    lines += ["**Checks made:**", ""]  # a blank line, so the page draws the list
    steps = []
    for check in result["checks"]:
        outcome = "passed" if check["passed"] else "failed"
        lines.append(f"- {check['rule_id']} {check['name']}: {outcome} ({_strip_markup(check['checked'])})")
        steps.append({"kind": "check", "title": f"{check['rule_id']} {check['name']}: {outcome}", "detail": check["checked"]})
    decision_title = {"approved": "approved (AUTO-001)", "refused": f"refused ({result['decided_by']})",
                      "manager_review": "marked for your manager's review"}[result["decision"]]
    detail = f"Saved as {claim_id} with {len(result['checks'])} checks"
    if result["flagged"]:
        detail += "; flagged"
    steps.append({"kind": "check", "title": f"Decision: {decision_title}", "detail": detail})
    # The rules behind the decision, from the handbook by heading (no AI call); no confidence meter
    rule_ids = list(dict.fromkeys(check["rule_id"] for check in result["checks"]))
    response = {"reply": "\n".join(lines), "steps": steps, "usage": _usage(0, start)}
    citations = claim_decision.rule_passages(rule_ids)
    if citations:
        response["citations"] = citations
    return response


def _waiting_claim_response(text: str, employee: dict, waiting: dict) -> dict | None:
    """A reply while a claim waits: confirm, cancel or correct. None for anything else."""
    start = time.time()
    employee_id = employee["employee_id"]
    reply = _normalise_reply(text)
    if reply in CONFIRM_WORDS:
        return _decide_response(employee, waiting)
    if reply in CANCEL_WORDS:
        claims_store.delete_waiting_claim(employee_id)
        return {"reply": f"Cancelled. Nothing was filed for {_claim_line(waiting)}.",
                "steps": [{"kind": "check", "title": "Cancelled the waiting claim"}], "usage": _usage(0, start)}
    fields, error = _parse_corrections(text)
    if error:
        return {"reply": f"{error} Your receipt is still waiting: {_claim_line(waiting)}.",
                "steps": [{"kind": "check", "title": "Correction not understood", "detail": error}],
                "usage": _usage(0, start), "choices": list(CLAIM_CHOICES)}
    if not fields:
        return None
    updated = dict(waiting)
    updated.update(fields)
    claims_store.save_waiting_claim(employee_id, updated)
    names = {"vendor": "vendor", "expense_date": "date", "amount": "total"}
    steps = [
        {"kind": "check", "title": f"Corrected the {names[f]}",
         "detail": _rupees(v) if f == "amount" else str(v)}
        for f, v in fields.items()
    ]
    return _confirm_response(updated, steps, _usage(0, start))


def handle_image(message: dict, employee: dict) -> dict:
    """An attached image starts a claim."""
    return _receipt_response(message, employee)


def handle_waiting(text: str, employee: dict) -> dict | None:
    """A reply while a claim waits for this employee: confirm, cancel or correct. None otherwise."""
    waiting = claims_store.get_waiting_claim(employee["employee_id"])
    if not waiting:
        return None
    return _waiting_claim_response(text, employee, waiting)


def reminder_for(employee_id: str) -> str | None:
    """A line reminding the employee of a claim still waiting, or None."""
    waiting = claims_store.get_waiting_claim(employee_id)
    return _reminder(waiting) if waiting else None
