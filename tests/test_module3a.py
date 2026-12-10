"""Module 3a: the claims tool. LOCKED: don't change this file; add your own tests in a new file.

These tests start the real MCP server and call it the way the desk does.
They need no API key: the claims tool reads data/expense_claims.csv only.
"""

import pytest

from mcp_runtime import call_tool, run_with_mcp

TOOL = "get_my_expense_claims"


def claims_for(asker_id):
    return run_with_mcp(lambda session: call_tool(session, TOOL, {}, asker_id))


def test_the_tool_exists():
    async def tool_names(session):
        return [t.name for t in (await session.list_tools()).tools]
    assert TOOL in run_with_mcp(tool_names), "The MCP server has no get_my_expense_claims tool yet."


def test_an_employee_sees_only_their_own_claims():
    claims = claims_for("E017")
    assert [c["claim_id"] for c in claims] == ["EXP-0033"]


def test_claims_come_newest_first():
    claims = claims_for("E012")
    assert {c["employee_id"] for c in claims} == {"E012"}
    assert [c["claim_id"] for c in claims] == ["EXP-0031", "EXP-0027"]


def test_each_claim_has_the_described_fields():
    claim = claims_for("E017")[0]
    for field in ("claim_id", "employee_id", "expense_date", "vendor", "category", "amount", "status", "submitted_on"):
        assert field in claim, f"The claim has no {field} field."
    assert claim["expense_date"] == "2026-12-07"


def test_the_tool_takes_no_inputs():
    """The model writes a tool's arguments, so the tool must give it no way to name an employee."""
    async def input_schema(session):
        tool = next(t for t in (await session.list_tools()).tools if t.name == TOOL)
        return tool.inputSchema
    schema = run_with_mcp(input_schema)
    assert not schema.get("properties"), f"The tool has inputs: {list(schema.get('properties', {}))}"


def test_a_call_with_no_asker_is_refused():
    async def call_without_meta(session):
        return await session.call_tool(TOOL, arguments={})
    result = run_with_mcp(call_without_meta)
    message = result.content[0].text if result.content else ""
    assert result.isError, "A call with no asker in _meta must fail."
    assert "asker" in message.lower(), f"The error should say the asker is missing; it says: {message!r}"


def test_an_unknown_employee_gets_no_claims():
    assert claims_for("E999") == []
