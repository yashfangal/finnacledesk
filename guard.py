"""Module 3b: the guard. It runs before the agent, so a refused message never reaches the AI model."""

import re

STAFF_ID = re.compile(r"\b[Ee]\d{3,4}\b")


def refusal_for(text: str, asker_id: str) -> dict | None:
    """Refuse a message that names another employee's staff ID.

    Staff IDs look like E012; people may type them in lower case too (e012).
    Return None if the message may go on: it names no staff ID, or only the asker's own.
    Otherwise return {"title": "...", "reason": "..."}, in plain words for the employee.
    """
    others = [m for m in STAFF_ID.findall(text) if m.upper() != asker_id.upper()]
    if not others:
        return None
    return {
        "title": "Only your own claims",
        "reason": "You can only see your own expense claims. Other employees' claims are private.",
    }
