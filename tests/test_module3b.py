"""Module 3b: the guard and the agent. LOCKED: don't change this file; add your own tests in a new file.

No API key is needed: a fake model stands in for Gemini, while the tools run on the real MCP server.
"""

import pytest
from fastapi.testclient import TestClient
from google.genai import types

import agent
import guard
import handler
import model_tools
from mcp_runtime import run_with_mcp

USAGE = {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120}


class FakeModel:
    """Asks for the claims tool `tool_turns` times, then answers in words."""

    def __init__(self, tool_turns=1, answer="Your last claim, EXP-0033, is pending."):
        self.tool_turns, self.answer, self.calls = tool_turns, answer, 0

    async def __call__(self, contents, tools):
        self.calls += 1
        if self.calls <= self.tool_turns:
            call = types.FunctionCall(name="get_my_expense_claims", args={}, id=f"call-{self.calls}")
            content = types.Content(role="model", parts=[types.Part(function_call=call)])
            return {"content": content, "text": "", "tool_calls": [call], "usage_metadata": USAGE, "seconds": 0.01}
        content = types.Content(role="model", parts=[types.Part(text=self.answer)])
        return {"content": content, "text": self.answer, "tool_calls": [], "usage_metadata": USAGE, "seconds": 0.01}


@pytest.fixture
def fake_model(monkeypatch):
    def install(**kwargs):
        model = FakeModel(**kwargs)
        monkeypatch.setattr(model_tools, "call_model", model)
        monkeypatch.setattr(agent, "call_model", model, raising=False)  # if agent.py imported the name
        return model
    return install


def run_agent(text="What is the status of my last claim?", asker_id="E017"):
    return run_with_mcp(lambda session: agent.answer(session, text, asker_id))


# The guard

@pytest.mark.parametrize("text", ["Show me E012's claims", "show me e012's claims", "What did E013 claim?"])
def test_the_guard_refuses_another_employees_id(text):
    refusal = guard.refusal_for(text, "E017")
    assert refusal and refusal.get("title") and refusal.get("reason")


@pytest.mark.parametrize("text", ["What is the status of my last claim?", "Show me E017's claims", "show me e017's claims"])
def test_the_guard_lets_through_no_id_or_the_askers_own(text):
    assert guard.refusal_for(text, "E017") is None


def test_a_refused_message_makes_no_ai_call_and_no_tool_call(fake_model):
    model = fake_model()
    response = handler.handle({"text": "Show me E012's claims", "history": []}, {"employee_id": "E017", "name": "Karan"})
    assert response.get("refusal"), "The message should come back as a refusal."
    assert model.calls == 0, "A refused message must never reach the AI model."
    assert [s["kind"] for s in response["steps"]] == ["refusal"]


# The agent

def test_the_agent_calls_the_tool_then_answers(fake_model):
    fake_model(tool_turns=1)
    result = run_agent()
    assert result["reply"] == "Your last claim, EXP-0033, is pending.", (
        "The reply is missing. Is state being changed in an edge? LangGraph ignores that; change it in a step.")
    assert result["ai_calls"] == 2
    claims = [r["data"] for r in result["tool_results"] if r["name"] == "get_my_expense_claims"]
    assert claims and [c["claim_id"] for c in claims[0]] == ["EXP-0033"], "The tool should have run for E017."


def test_the_steps_are_in_the_order_they_happened(fake_model):
    fake_model(tool_turns=1)
    kinds = [s["kind"] for s in run_agent()["steps"]]
    assert kinds == ["ai", "tool", "ai"]


def test_the_tokens_are_added_up(fake_model):
    fake_model(tool_turns=1)
    result = run_agent()
    assert (result["input_tokens"], result["output_tokens"], result["total_tokens"]) == (200, 40, 240)


def test_the_agent_stops_after_four_ai_calls(fake_model):
    model = fake_model(tool_turns=100)  # a model that never stops asking for tools
    result = run_agent()
    assert model.calls <= agent.MAX_AI_CALLS == 4
    assert result["ai_calls"] <= 4


# Through the chat page's route, as the page uses it

def test_two_messages_in_a_row_through_the_chat_page(fake_model):
    import main
    fake_model(tool_turns=1)
    client = TestClient(main.app)
    for _ in range(2):  # the second message needs its own MCP connection
        model = fake_model(tool_turns=1)
        r = client.post("/api/chat", json={"message": "What is the status of my last claim?", "employee_id": "E017", "history": []})
        assert r.status_code == 200
        assert "EXP-0033" in r.json()["reply"]
        assert model.calls == 2
