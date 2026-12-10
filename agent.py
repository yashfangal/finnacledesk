"""Module 3b: the agent. The AI model decides which tool to call; the desk calls it; the model answers.

Use the helpers in model_tools.py: list_tools(), call_model(), call_tool(), tool_reply(),
ai_step() and tool_step().
"""

import operator
import time
from typing import Annotated, TypedDict

from google.genai import types
from langgraph.graph import END, StateGraph
from mcp import ClientSession

import model_tools

MAX_AI_CALLS = 4  # a confused model must not loop and spend money


class State(TypedDict):
    messages: Annotated[list, operator.add]      # the conversation, as Gemini's Content objects
    steps: Annotated[list, operator.add]         # "What I did", in order
    tool_results: Annotated[list, operator.add]
    tool_calls: list                             # what the model asked for in its last reply
    ai_calls: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    reply: str


async def answer(session: ClientSession, text: str, asker_id: str) -> dict:
    """Answer one message with a LangGraph StateGraph: a model step, a tool step, and a routing edge.

    Start the conversation with the employee's message:
        [types.Content(role="user", parts=[types.Part(text=text)])]
    After the model step, the edge goes to the tool step if the model asked for tools (and fewer
    than MAX_AI_CALLS calls have been made), otherwise it ends. After the tool step, go back to the
    model. Change state only inside the steps; LangGraph ignores state changed in an edge.

    Return a dict with:
    - reply: the model's final text ("" if it stopped at the limit without one);
    - steps: the "What I did" lines in the order they happened (use ai_step() and tool_step());
    - ai_calls, input_tokens, output_tokens, total_tokens: summed over the AI calls;
    - tool_results: a list of {"name": tool name, "data": what the tool returned}.
    """
    tools = await model_tools.list_tools(session)

    async def model_step(state: State) -> dict:
        result = await model_tools.call_model(state["messages"], tools)
        usage = result["usage_metadata"]
        number = state["ai_calls"] + 1
        return {
            "messages": [result["content"]],
            "steps": [model_tools.ai_step(number, result)],
            "tool_calls": result["tool_calls"],
            "ai_calls": number,
            "input_tokens": state["input_tokens"] + usage["input_tokens"],
            "output_tokens": state["output_tokens"] + usage["output_tokens"],
            "total_tokens": state["total_tokens"] + usage["total_tokens"],
            "reply": result["text"],
        }

    async def tool_step(state: State) -> dict:
        steps, results, replies = [], [], []
        for call in state["tool_calls"]:
            start = time.time()
            try:
                data = await model_tools.call_tool(session, call.name, dict(call.args or {}), asker_id)
                results.append({"name": call.name, "data": data})
            except Exception as e:  # the model hears about the failure and can answer anyway
                data = e
            steps.append(model_tools.tool_step(call.name, data, round(time.time() - start, 2)))
            replies.append((call, data))
        return {"messages": [model_tools.tool_reply(replies)], "steps": steps, "tool_results": results}

    def route(state: State) -> str:
        """The edge: only chooses where to go next. It changes nothing."""
        if state["tool_calls"] and state["ai_calls"] < MAX_AI_CALLS:
            return "tools"
        return "end"

    graph = StateGraph(State)
    graph.add_node("model", model_step)
    graph.add_node("tools", tool_step)
    graph.set_entry_point("model")
    graph.add_conditional_edges("model", route, {"tools": "tools", "end": END})
    graph.add_edge("tools", "model")

    final = await graph.compile().ainvoke({
        "messages": [types.Content(role="user", parts=[types.Part(text=text)])],
        "steps": [], "tool_results": [], "tool_calls": [],
        "ai_calls": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "reply": "",
    })
    reply = final["reply"] if not final["tool_calls"] else ""  # stopped at the limit mid-way: no answer
    return {key: final[key] for key in ("steps", "ai_calls", "input_tokens", "output_tokens", "total_tokens", "tool_results")} | {"reply": reply}
