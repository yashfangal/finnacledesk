"""Test settings. Tests make no LangSmith traces: they run often, and a free LangSmith account has a monthly limit."""

import os

os.environ["LANGSMITH_TRACING"] = "false"
