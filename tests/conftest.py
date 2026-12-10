"""Test settings (given).

- No LangSmith traces: tests run often, and a free LangSmith account has a monthly limit.
- A fresh claims database for each test run (from Module 4), so the claims you file in the
  chat page never change what the tests see. The MCP server gets the same setting.
- A fixed course date, so date rules give the same answer every time.
"""

import os
import tempfile

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["FINNACLE_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="finnacle-test-"), "claims.db")
os.environ.setdefault("APP_NOW", "2026-12-09T14:45:00+05:30")
