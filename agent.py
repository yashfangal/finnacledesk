"""Module 3b: the agent. The AI model decides which tool to call; the desk calls it; the model answers.

Use the helpers in model_tools.py: list_tools(), call_model(), call_tool(), tool_reply(),
ai_step() and tool_step().
"""

import time
from typing import TypedDict

from google.genai import types
from langgraph.graph import END, StateGraph
from mcp import ClientSession

from model_tools import ai_step, call_model, call_tool, list_tools, tool_reply, tool_step

MAX_AI_CALLS = 4  # a confused model must not loop and spend money


class State(TypedDict):
    """The agent's state that flows through the graph."""
    conversation: list[types.Content]
    reply: str
    steps: list[dict]
    ai_calls: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    tool_results: list[dict]


def route_after_model(state: State) -> str:
    """Decide where to go after the model step: END or to tools.
    
    Stop if we've hit the AI call limit, or if the model gave a text answer
    without requesting tools. Otherwise go to the tools node.
    """
    # Check the limit first
    if state["ai_calls"] >= MAX_AI_CALLS:
        return END
    
    # Get the last message (the model's latest reply)
    last_message = state["conversation"][-1]
    
    # Check if it has any tool calls
    has_tool_calls = any(part.function_call for part in last_message.parts if hasattr(part, 'function_call'))
    
    if not has_tool_calls:
        return END
    
    return "tools"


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
    
    # Define the model node as a nested function so it can access session
    async def model_node(state: State) -> State:
        """Call the AI model with the current conversation and available tools."""
        # Get the tools available from the MCP server
        tools = await list_tools(session)
        
        # Call the model
        result = await call_model(state["conversation"], tools)
        
        # Append the model's reply to the conversation
        state["conversation"].append(result["content"])
        
        # Increment AI call counter
        state["ai_calls"] += 1
        
        # Update token counters
        usage = result["usage_metadata"]
        state["input_tokens"] += usage["input_tokens"]
        state["output_tokens"] += usage["output_tokens"]
        state["total_tokens"] += usage["total_tokens"]
        
        # Add the AI step to the steps list
        state["steps"].append(ai_step(state["ai_calls"], result))
        
        # If the model gave a text answer, store it
        if result["text"]:
            state["reply"] = result["text"]
        
        return state
    
    # Define the tools node as a nested function so it can access session and asker_id
    async def tools_node(state: State) -> State:
        """Call the tools the model requested."""
        # Get the last message (the model's latest reply with tool requests)
        last_message = state["conversation"][-1]
        
        # Extract the tool calls
        tool_calls = [part.function_call for part in last_message.parts if hasattr(part, 'function_call') and part.function_call]
        
        # Call each tool and collect results
        calls_and_results = []
        for call in tool_calls:
            start = time.time()
            try:
                result = await call_tool(session, call.name, call.args, asker_id)
            except Exception as e:
                result = e
            seconds = round(time.time() - start, 2)
            
            # Add the tool step to the steps list (using the imported helper)
            state["steps"].append(tool_step(call.name, result, seconds))
            
            # Store the tool result
            state["tool_results"].append({"name": call.name, "data": result})
            
            # Collect for the tool_reply message
            calls_and_results.append((call, result))
        
        # Append the tool results as a message back to the conversation
        state["conversation"].append(tool_reply(calls_and_results))
        
        return state
    
    # Initialize the state
    initial_state: State = {
        "conversation": [types.Content(role="user", parts=[types.Part(text=text)])],
        "reply": "",
        "steps": [],
        "ai_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "tool_results": [],
    }
    
    # Build the StateGraph
    graph = StateGraph(State)
    
    # Add nodes
    graph.add_node("model", model_node)
    graph.add_node("tools", tools_node)
    
    # Set entry point
    graph.set_entry_point("model")
    
    # Add conditional edge from model
    graph.add_conditional_edges("model", route_after_model, {"tools": "tools", END: END})
    
    # Add edge from tools back to model
    graph.add_edge("tools", "model")
    
    # Compile the graph
    app = graph.compile()
    
    # Run the graph
    final_state = await app.ainvoke(initial_state)
    
    # Return the final state as a dict
    return dict(final_state)
