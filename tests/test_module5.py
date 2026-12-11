"""Module 5: signed links and "first click wins". LOCKED: don't change this file; add your own tests in a new file.

No API key, no web server: these tests call your functions in links.py directly.
"""

import sqlite3

from links import check_token, make_token, record_decision, sign

KEY = b"k" * 32
NOW = 1_800_000_000
LATER = NOW + 48 * 3600


def test_the_signature_is_hmac_sha256_in_hex():
    assert sign("EXP-0035.approve.1800172800", KEY) == "c4cc7040613084bd8ff103de8d4a19e38484fc1427fd9ca78c7308e21764bf9c"
    assert sign("a", KEY) != sign("b", KEY) and sign("a", KEY) != sign("a", b"other-key" * 4)
    assert all(c in "0123456789abcdef" for c in sign("a", KEY))


def test_a_good_link_works():
    token = make_token("EXP-0035", "approve", LATER, KEY)
    assert token.startswith("EXP-0035.approve.") and token.count(".") == 3
    assert check_token(token, KEY, NOW) == ("ok", "EXP-0035", "approve")


def test_a_changed_letter_is_refused():
    token = make_token("EXP-0035", "approve", LATER, KEY)
    for changed in (token[:-1] + ("0" if token[-1] != "0" else "1"),           # in the signature
                    token.replace("approve", "reject"),                         # the decision
                    token.replace("EXP-0035", "EXP-0036"),                      # the claim
                    token.replace(str(LATER), str(LATER + 1))):                 # the expiry
        assert check_token(changed, KEY, NOW) == ("invalid", "", "")


def test_a_link_signed_with_another_key_is_refused():
    assert check_token(make_token("EXP-0035", "approve", LATER, b"x" * 32), KEY, NOW)[0] == "invalid"


def test_a_badly_formed_token_is_refused():
    for bad in ("", "EXP-0035.approve", "EXP-0035.pay.1800172800." + "a" * 64, "nonsense"):
        assert check_token(bad, KEY, NOW) == ("invalid", "", "")


def test_an_expired_link_is_refused():
    token = make_token("EXP-0035", "reject", NOW - 1, KEY)
    assert check_token(token, KEY, NOW) == ("expired", "EXP-0035", "reject")
    assert check_token(make_token("EXP-0035", "reject", NOW, KEY), KEY, NOW)[0] == "expired"


def database():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE claims (claim_id TEXT PRIMARY KEY, status TEXT, decided_by TEXT)")
    conn.execute("INSERT INTO claims VALUES ('EXP-0035', 'manager_review', '')")
    return conn


def test_the_first_click_records_the_decision():
    conn = database()
    assert record_decision(conn, "EXP-0035", "approved") is True
    assert conn.execute("SELECT status, decided_by FROM claims").fetchone() == ("approved", "manager")


def test_a_second_click_changes_nothing():
    conn = database()
    record_decision(conn, "EXP-0035", "approved")
    assert record_decision(conn, "EXP-0035", "rejected") is False
    assert conn.execute("SELECT status FROM claims").fetchone() == ("approved",)


def test_a_claim_that_is_not_waiting_is_never_changed():
    conn = database()
    conn.execute("UPDATE claims SET status = 'refused'")
    assert record_decision(conn, "EXP-0035", "approved") is False
    assert conn.execute("SELECT status FROM claims").fetchone() == ("refused",)
