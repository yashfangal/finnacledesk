"""The claims store (Module 4): SQLite in data/claims.db. Given: you don't need to change it.

Three tables: claims (started from data/expense_claims.csv), claim_checks (one
row per check, linked by claim ID) and waiting_claims (one per employee).
Every function opens its own connection and closes it before returning.
"""

import csv
import logging
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from app_now import get_app_now

logger = logging.getLogger(__name__)

PROJECT_FOLDER = Path(__file__).parent.absolute()
DEFAULT_DB_PATH = PROJECT_FOLDER / "data" / "claims.db"


def db_path() -> Path:
    """data/claims.db, or the file named in FINNACLE_DB_PATH (the tests use a fresh one)."""
    return Path(os.getenv("FINNACLE_DB_PATH") or DEFAULT_DB_PATH)
SEED_CSV = PROJECT_FOLDER / "data" / "expense_claims.csv"

CLAIM_FIELDS = [
    "claim_id", "employee_id", "expense_date", "vendor", "category",
    "amount", "status", "decided_by", "submitted_on",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id     TEXT PRIMARY KEY,
    employee_id  TEXT NOT NULL,
    expense_date TEXT NOT NULL,
    vendor       TEXT NOT NULL,
    category     TEXT NOT NULL,
    amount       REAL NOT NULL,
    status       TEXT NOT NULL,
    decided_by   TEXT NOT NULL DEFAULT '',
    submitted_on TEXT NOT NULL,
    flagged      INTEGER NOT NULL DEFAULT 0,
    flag_reason  TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS claim_checks (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    position INTEGER NOT NULL,
    rule_id  TEXT NOT NULL,
    name     TEXT NOT NULL,
    checked  TEXT NOT NULL,
    passed   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS waiting_claims (
    employee_id        TEXT PRIMARY KEY,
    vendor             TEXT NOT NULL,
    expense_date       TEXT NOT NULL,
    amount             REAL NOT NULL,
    category           TEXT NOT NULL,
    printed_text       TEXT NOT NULL DEFAULT '',
    instructions_found TEXT NOT NULL DEFAULT ''
);
"""

WAITING_FIELDS = ["vendor", "expense_date", "amount", "category", "printed_text", "instructions_found"]


def normalise_vendor(vendor: str) -> str:
    """Lower case, spaces trimmed, runs of spaces inside reduced to one."""
    return re.sub(r"\s+", " ", (vendor or "").strip()).lower()


def _connect() -> sqlite3.Connection:
    """A new connection. Callers wrap it in closing(), so it is always closed."""
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_db() -> None:
    """Create the tables if missing, and fill the claims table from the CSV if it is empty."""
    db_path().parent.mkdir(parents=True, exist_ok=True)
    with closing(_connect()) as conn:
        with conn:
            conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]:
            return
        if not SEED_CSV.exists():
            logger.warning("%s not found; the claims table starts empty", SEED_CSV.name)
            return
        with open(SEED_CSV, "r", encoding="utf-8") as f:
            rows = [
                (r["claim_id"], r["employee_id"], r["expense_date"], r["vendor"], r["category"],
                 float(r["amount"]), r["status"], r["decided_by"] or "", r["submitted_on"])
                for r in csv.DictReader(f)
            ]
        with conn:
            conn.executemany(
                "INSERT OR IGNORE INTO claims (claim_id, employee_id, expense_date, vendor, category, "
                "amount, status, decided_by, submitted_on) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
        logger.info("Claims table started from %s (%d claims)", SEED_CSV.name, len(rows))


def get_claims_for(employee_id: str) -> list[dict]:
    """That employee's claims, newest expense_date first, with the nine CSV fields."""
    ensure_db()
    with closing(_connect()) as conn:
        rows = conn.execute(
            f"SELECT {', '.join(CLAIM_FIELDS)} FROM claims WHERE employee_id = ? "
            "ORDER BY expense_date DESC, claim_id DESC",
            (employee_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def find_duplicates(employee_id: str, vendor: str, expense_date: str) -> list[str]:
    """Claim IDs with the same employee, normalised vendor and date, whatever their status."""
    ensure_db()
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT claim_id, vendor FROM claims WHERE employee_id = ? AND expense_date = ? ORDER BY claim_id",
            (employee_id, expense_date),
        ).fetchall()
    wanted = normalise_vendor(vendor)
    return [row["claim_id"] for row in rows if normalise_vendor(row["vendor"]) == wanted]


def save_decided_claim(claim: dict, result: dict) -> str:
    """Write the claim, one row per check, and remove the waiting claim, in one transaction.

    Returns the new claim ID. If any step fails, nothing is written.
    """
    ensure_db()
    submitted_on = get_app_now().date().isoformat()
    with closing(_connect()) as conn:
        conn.isolation_level = None  # we manage the transaction ourselves
        conn.execute("BEGIN IMMEDIATE")
        try:
            numbers = [
                int(m.group(1))
                for (claim_id,) in conn.execute("SELECT claim_id FROM claims")
                if (m := re.fullmatch(r"EXP-(\d+)", claim_id))
            ]
            claim_id = f"EXP-{(max(numbers) if numbers else 0) + 1:04d}"
            conn.execute(
                "INSERT INTO claims (claim_id, employee_id, expense_date, vendor, category, amount, "
                "status, decided_by, submitted_on, flagged, flag_reason) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (claim_id, claim["employee_id"], claim["expense_date"], claim["vendor"].strip(),
                 claim["category"], float(claim["amount"]), result["decision"], result["decided_by"],
                 submitted_on, int(bool(result["flagged"])), result["flag_reason"]),
            )
            conn.executemany(
                "INSERT INTO claim_checks (claim_id, position, rule_id, name, checked, passed) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (claim_id, position, check["rule_id"], check["name"], check["checked"], int(bool(check["passed"])))
                    for position, check in enumerate(result["checks"], start=1)
                ],
            )
            conn.execute("DELETE FROM waiting_claims WHERE employee_id = ?", (claim["employee_id"],))
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
    logger.info("Saved claim %s (%s) with %d checks", claim_id, result["decision"], len(result["checks"]))
    return claim_id


def get_checks_for(claim_id: str) -> list[dict]:
    """The stored trail of a claim, in order."""
    ensure_db()
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT position, rule_id, name, checked, passed FROM claim_checks WHERE claim_id = ? ORDER BY position",
            (claim_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def save_waiting_claim(employee_id: str, fields: dict) -> None:
    """Keep this employee's waiting claim, replacing any earlier one."""
    ensure_db()
    values = [
        fields.get("vendor", ""), fields.get("expense_date", ""), float(fields.get("amount") or 0),
        fields.get("category", "meal"), fields.get("printed_text", ""), fields.get("instructions_found", ""),
    ]
    with closing(_connect()) as conn:
        with conn:
            conn.execute(
                "INSERT OR REPLACE INTO waiting_claims (employee_id, vendor, expense_date, amount, category, "
                "printed_text, instructions_found) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [employee_id, *values],
            )


def get_waiting_claim(employee_id: str) -> dict | None:
    """This employee's waiting claim, or None."""
    ensure_db()
    with closing(_connect()) as conn:
        row = conn.execute(
            f"SELECT employee_id, {', '.join(WAITING_FIELDS)} FROM waiting_claims WHERE employee_id = ?",
            (employee_id,),
        ).fetchone()
    return dict(row) if row else None


def delete_waiting_claim(employee_id: str) -> bool:
    """Remove this employee's waiting claim. True if there was one."""
    ensure_db()
    with closing(_connect()) as conn:
        with conn:
            cursor = conn.execute("DELETE FROM waiting_claims WHERE employee_id = ?", (employee_id,))
            return cursor.rowcount > 0
