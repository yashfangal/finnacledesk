"""Manager approval (Module 5): signed Approve and Reject links, decided exactly once.
Given: you don't need to change this file. It calls your functions in links.py.

Other modules call request_approval(claim) for a claim that Module 4 marked
manager_review. The manager's pages live in approval_pages.py; this file has
no FastAPI import, so the claims tool can use status_words() cheaply.

Terminal commands, for testing without a browser:
    uv run approvals.py list
    uv run approvals.py decide "<link>"

A token is claim_id.decision.expiry.signature: the signature is HMAC-SHA256
(hex) over the first three parts, made with the key in data/approval.key,
which the desk creates itself the first time and which never leaves this file.
Link expiry uses the real clock (UTC), never APP_NOW.
"""

import argparse
import csv
import logging
import os
import re
import secrets
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import claims_store
import links

logger = logging.getLogger(__name__)

PROJECT_FOLDER = Path(__file__).parent.absolute()
KEY_NAME = "approval.key"
KEY_PATH: Path | None = None  # tests may set this; otherwise the key sits next to the claims database
EMPLOYEES_CSV = PROJECT_FOLDER / "data" / "employees.csv"
LINK_BASE = "http://127.0.0.1:8000/approve?t="
LINK_HOURS = 48
DECISIONS = {"approve": "approved", "reject": "rejected"}

TOKEN_PATTERN = re.compile(r"(EXP-\d+)\.(approve|reject)\.(\d{1,12})\.([0-9a-f]{64})")

SCHEMA = """
CREATE TABLE IF NOT EXISTS approval_requests (
    claim_id   TEXT PRIMARY KEY REFERENCES claims(claim_id),
    issued_at  TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    decision   TEXT NOT NULL DEFAULT '',
    decided_at TEXT NOT NULL DEFAULT ''
);
"""

FACT_FIELDS = ["claim_id", "employee_id", "expense_date", "vendor", "category", "amount", "status", "decided_by"]


# --- The clock, the key and the signature ---

def _now() -> datetime:
    """The real clock in UTC. Link expiry never uses APP_NOW."""
    return datetime.now(timezone.utc)


def key_path() -> Path:
    """data/approval.key: next to the claims database, so a test that moves the database moves the key too."""
    return KEY_PATH or claims_store.db_path().parent / KEY_NAME


def _load_key() -> bytes:
    """The signing key, created the first time it is needed (32 random bytes, owner-only file)."""
    path = key_path()
    try:
        return path.read_bytes()
    except FileNotFoundError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:  # another process made it first: use theirs
        return path.read_bytes()
    with os.fdopen(fd, "wb") as f:
        f.write(secrets.token_bytes(32))
    logger.info("Created a new approval signing key in %s", path.name)
    return path.read_bytes()


def make_token(claim_id: str, decision: str, expires_at: int) -> str:
    return links.make_token(claim_id, decision, expires_at, _load_key())


def make_link(claim_id: str, decision: str, expires_at: int) -> str:
    return LINK_BASE + make_token(claim_id, decision, expires_at)


# --- The database ---

def _connect() -> sqlite3.Connection:
    """A new connection to the claims database (read at call time, so tests can use a copy)."""
    conn = sqlite3.connect(claims_store.db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_tables() -> None:
    claims_store.ensure_db()
    with closing(_connect()) as conn:
        with conn:
            conn.executescript(SCHEMA)


def _stored_request(conn: sqlite3.Connection, claim_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT claim_id, issued_at, expires_at, decision, decided_at FROM approval_requests WHERE claim_id = ?",
        (claim_id,),
    ).fetchone()


def _claim_row(conn: sqlite3.Connection, claim_id: str) -> dict | None:
    row = conn.execute(f"SELECT {', '.join(FACT_FIELDS)} FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
    return dict(row) if row else None


# --- Checking a token ---

def check_token(token: str) -> tuple[str, str, str]:
    """Returns (outcome, claim_id, decision); outcome is ok, invalid or expired.

    Your links.check_token() checks the form, the signature and the expiry. Then this checks
    that the expiry is the one stored for that claim, so a link from before a database reset
    cannot act on a new claim with the same ID.
    """
    outcome, claim_id, decision = links.check_token((token or "").strip(), _load_key(), int(_now().timestamp()))
    if outcome == "invalid":
        return "invalid", "", ""
    expiry = int((token or "").strip().split(".")[2])
    ensure_tables()
    with closing(_connect()) as conn:
        stored = _stored_request(conn, claim_id)
    if stored is None or stored["expires_at"] != expiry:
        return "invalid", "", ""
    return outcome, claim_id, decision


def token_from_link(text: str) -> str:
    """The token from a full link (?t=...) or a bare token."""
    text = (text or "").strip()
    if "t=" in text and ("://" in text or text.startswith("/") or text.startswith("?")):
        values = parse_qs(urlparse(text).query).get("t")
        return values[0] if values else ""
    return text


# --- Asking for a decision ---

def request_approval(claim: dict) -> dict:
    """Make (once) and return the Approve and Reject links for a claim waiting for the manager.

    The claim needs its claim_id; its status is read from the database. Calling
    this again returns the same links, even after they have expired.
    """
    claim_id = claim["claim_id"]
    ensure_tables()
    issued = _now().replace(microsecond=0)
    expires_at = int((issued + timedelta(hours=LINK_HOURS)).timestamp())
    with closing(_connect()) as conn:
        with conn:
            row = _claim_row(conn, claim_id)
            if row is None or row["status"] != "manager_review":
                raise ValueError(f"Claim {claim_id} is not waiting for the manager")
            conn.execute(
                "INSERT OR IGNORE INTO approval_requests (claim_id, issued_at, expires_at) VALUES (?, ?, ?)",
                (claim_id, issued.isoformat(), expires_at),
            )
            stored = _stored_request(conn, claim_id)
    expires_at = stored["expires_at"]
    return {
        "claim_id": claim_id,
        "approve_link": make_link(claim_id, "approve", expires_at),
        "reject_link": make_link(claim_id, "reject", expires_at),
        "issued_at": stored["issued_at"],
        "expires_at": expires_at,
        "expired": _now().timestamp() >= expires_at,
    }


def _employee_names() -> dict:
    try:
        with open(EMPLOYEES_CSV, "r", encoding="utf-8") as f:
            return {row["employee_id"]: row["name"] for row in csv.DictReader(f)}
    except (OSError, KeyError) as e:
        logger.warning("Could not read employee names: %s", e)
        return {}


def _failed_checks(claim_id: str) -> list[dict]:
    return [c for c in claims_store.get_checks_for(claim_id) if not c["passed"]]


def _with_details(claim: dict, names: dict) -> dict:
    claim = dict(claim)
    claim["employee_name"] = names.get(claim["employee_id"], claim["employee_id"])
    claim["failed_checks"] = _failed_checks(claim["claim_id"])
    return claim


def waiting_claims() -> list[dict]:
    """Every claim waiting for the manager, oldest first, with its facts, failed checks and links."""
    ensure_tables()
    with closing(_connect()) as conn:
        rows = conn.execute(
            f"SELECT {', '.join(FACT_FIELDS)} FROM claims WHERE status = 'manager_review' "
            "ORDER BY submitted_on, claim_id"
        ).fetchall()
    names = _employee_names()
    result = []
    for row in rows:
        claim = _with_details(dict(row), names)
        claim["links"] = request_approval(claim)
        result.append(claim)
    return result


def view_for_token(token: str) -> dict:
    """What the confirm page shows for a link. Reads only; records nothing."""
    outcome, claim_id, decision = check_token(token)
    view = {"outcome": outcome, "claim_id": claim_id, "decision": decision}
    if outcome != "ok":
        return view
    with closing(_connect()) as conn:
        claim = _claim_row(conn, claim_id)
    view["claim"] = _with_details(claim, _employee_names())
    view["waiting"] = claim["status"] == "manager_review"
    return view


# --- Recording the decision ---

def decide(token: str) -> dict:
    """Record the manager's decision for this link, if the claim is still waiting.

    One guarded UPDATE inside one transaction; the row count says whether this
    click was first. Returns outcome recorded, already, invalid or expired.
    """
    outcome, claim_id, decision = check_token(token)
    if outcome != "ok":
        logger.info("Approval link refused (%s)", outcome)
        return {"outcome": outcome, "claim_id": claim_id, "decision": decision}
    new_status = DECISIONS[decision]
    with closing(_connect()) as conn:
        conn.isolation_level = None  # we manage the transaction ourselves
        conn.execute("BEGIN IMMEDIATE")
        try:
            first = links.record_decision(conn, claim_id, new_status)
            if first:
                conn.execute(
                    "UPDATE approval_requests SET decision = ?, decided_at = ? WHERE claim_id = ?",
                    (decision, _now().replace(microsecond=0).isoformat(), claim_id),
                )
                conn.execute("COMMIT")
                logger.info("Manager decision recorded for %s: %s", claim_id, new_status)
                return {"outcome": "recorded", "claim_id": claim_id, "decision": decision, "status": new_status}
            conn.execute("ROLLBACK")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        stored = _claim_row(conn, claim_id)
    status = stored["status"] if stored else ""
    logger.info("Manager decision for %s already recorded (%s); nothing changed", claim_id, status)
    return {"outcome": "already", "claim_id": claim_id, "decision": decision, "status": status}


def result_message(result: dict) -> str:
    outcome = result["outcome"]
    if outcome == "recorded":
        return f"Decision recorded: {result['status']}"
    if outcome == "already":
        return f"Decision already recorded: {result['status']}. Nothing was changed."
    if outcome == "expired":
        return "This link has expired. Nothing was recorded."
    return "This link is not valid. Nothing was recorded."


# --- What the employee sees ---

def status_words(claim: dict) -> str:
    """A claim's status in plain words, for the employee."""
    status = claim.get("status") or ""
    decided_by = claim.get("decided_by") or ""
    if status == "manager_review":
        return "waiting for your manager's review"
    if status == "approved" and decided_by == "manager":
        return "approved by your manager"
    if status == "rejected":
        return "rejected by your manager"
    if status == "approved" and decided_by == "AUTO-001":
        return "approved automatically"
    if status == "refused":
        return f"refused ({decided_by})" if decided_by else "refused"
    return status


# --- Terminal commands ---

def _rupees(amount: float) -> str:
    return f"₹{amount:,.0f}" if float(amount).is_integer() else f"₹{amount:,.2f}"


def _print_list() -> int:
    claims = waiting_claims()
    if not claims:
        print("No claims are waiting for the manager.")
        return 0
    print(f"{len(claims)} claim(s) waiting for the manager:")
    for claim in claims:
        print()
        print(f"{claim['claim_id']}  {claim['employee_name']} ({claim['employee_id']})")
        print(f"  {claim['vendor']}, {claim['expense_date']}, {_rupees(claim['amount'])}, {claim['category']}")
        for check in claim["failed_checks"]:
            print(f"  Failed: {check['rule_id']} {check['name']} ({check['checked']})")
        if claim["links"]["expired"]:
            print("  Links expired")
        else:
            print(f"  Approve: {claim['links']['approve_link']}")
            print(f"  Reject:  {claim['links']['reject_link']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FinnacleDesk manager approvals (Module 5)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="print the claims waiting for the manager, with their links")
    decide_parser = commands.add_parser("decide", help="do what pressing Confirm on a link does")
    decide_parser.add_argument("link", help="an Approve or Reject link, or its token")
    args = parser.parse_args(argv)
    if args.command == "list":
        return _print_list()
    result = decide(token_from_link(args.link))
    print(result_message(result))
    return 0 if result["outcome"] in ("recorded", "already") else 2


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s - %(name)s - %(message)s")
    sys.exit(main())
