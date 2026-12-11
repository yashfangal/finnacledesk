"""The AI model and tool helpers the agent uses. You don't need to change this file.

- call_model() makes one traced Gemini call that may ask for tools. Gemini 3 needs its own
  reply (the Content object, with its thought signatures) passed back unchanged in the next
  call, so call_model() returns that Content for you to keep in the conversation.
- call_tool() calls an MCP tool with who is asking in the request's _meta.
- tool_reply() turns a tool's result into the message Gemini expects next.
- ai_step() and tool_step() make the "What I did" lines in the shape the chat page shows.
"""

import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from langsmith import traceable
from mcp import ClientSession
from tenacity import retry, retry_if_not_exception_type, stop_after_attempt, wait_exponential

import model_mode

from mcp_runtime import call_tool  # noqa: F401  (re-exported for the agent)

load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_INSTRUCTION = (
    "You are FinnacleDesk, the FinWorks Finance help desk. Use the tools to answer. "
    "For a Finance rule question, search the handbook and cite the rule ID (for example FIN-001) "
    "from the passages only. For a question about the employee's own claims, read their claims. "
    "If the tools don't answer the question, say so and suggest the Finance team. "
    "Only if the question has nothing to do with FinWorks rules, expenses or claims (for example sport, news "
    "or general knowledge), say instead: \"I only handle FinWorks expense and Finance policy questions "
    "from the handbook. This question is outside my scope.\" Keep answers short."
)


async def list_tools(session: ClientSession) -> list[dict]:
    """The MCP server's tools, as name, description and input schema."""
    listed = await session.list_tools()
    return [{"name": t.name, "description": t.description or "", "input_schema": t.inputSchema} for t in listed.tools]


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4), reraise=True,
       retry=retry_if_not_exception_type(model_mode.MissingRecording))
async def _generate(contents, config):
    # Module 6: live, record or replay, set by MODEL_MODE (see model_mode.py)
    return await model_mode.generate_async("agent", MODEL_NAME, contents, config)


@traceable(run_type="llm", name="gemini_agent_call",
           metadata={"ls_provider": "google_genai", "ls_model_name": MODEL_NAME})
async def call_model(contents: list[types.Content], tools: list[dict]) -> dict:
    """One AI call. Returns:
    - content: Gemini's own reply; append it to the conversation unchanged;
    - text: the reply's text ("" when it only asks for tools);
    - tool_calls: the tools it asks for (each has .name, .args and .id);
    - usage_metadata: input_tokens, output_tokens and total_tokens (shown in LangSmith);
    - seconds: how long the call took.
    """
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        tools=[types.Tool(function_declarations=[
            types.FunctionDeclaration(name=t["name"], description=t["description"],
                                      parameters_json_schema=t["input_schema"])
            for t in tools
        ])],
    )
    start = time.time()
    response = await _generate(contents, config)
    content = response.candidates[0].content
    parts = content.parts or []
    usage = response.usage_metadata
    return {
        "content": content,
        "text": "".join(p.text for p in parts if p.text and not p.thought).strip(),
        "tool_calls": [p.function_call for p in parts if p.function_call],
        "usage_metadata": {
            "input_tokens": usage.prompt_token_count or 0,
            "output_tokens": usage.candidates_token_count or 0,
            "total_tokens": usage.total_token_count or 0,
        },
        "seconds": round(time.time() - start, 2),
    }


def tool_reply(calls_and_results: list[tuple]) -> types.Content:
    """The message that gives Gemini the tool results: a list of (tool_call, result_or_error)."""
    parts = []
    for call, result in calls_and_results:
        response = {"error": str(result)} if isinstance(result, Exception) else {"result": result}
        parts.append(types.Part(function_response=types.FunctionResponse(id=call.id, name=call.name, response=response)))
    return types.Content(role="user", parts=parts)


def ai_step(number: int, result: dict) -> dict:
    return {"kind": "ai", "title": f"Asked Gemini (AI call {number})",
            "seconds": result["seconds"], "tokens": result["usage_metadata"]["total_tokens"]}


def tool_step(name: str, result, seconds: float) -> dict:
    if isinstance(result, Exception):
        return {"kind": "tool", "title": f"Called {name} (failed)", "detail": str(result)[:120], "seconds": seconds}
    kind = "search" if name == "search_handbook" else "tool"
    count = len(result) if isinstance(result, list) else 0
    return {"kind": kind, "title": f"Called {name}", "detail": f"{count} result" + ("" if count == 1 else "s"), "seconds": seconds}
