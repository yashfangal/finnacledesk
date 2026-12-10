# Code generation plan: Module 3b

## Step 1: Implement the guard function in `guard.py`
- [x] Import `re` module for regex matching
- [x] Write the `refusal_for(text, asker_id)` function:
  - Use `re.findall(r'\bE\d{3,4}\b', text, re.IGNORECASE)` to find all staff IDs
  - Normalize found IDs to uppercase for comparison
  - Normalize `asker_id` to uppercase
  - If any found ID does not match the asker's ID, return the refusal dict with the exact title and reason strings
  - Otherwise return `None`

## Step 2: Set up imports and constants in `agent.py`
- [x] Import LangGraph: `from langgraph.graph import StateGraph, END`
- [x] Import TypedDict: `from typing import TypedDict`
- [x] Import types from google.genai: `from google.genai import types`
- [x] Import time for measuring tool call duration
- [x] Import the helpers from model_tools: `list_tools`, `call_model`, `call_tool`, `tool_reply`, `ai_step`, `tool_step`

## Step 3: Define the State TypedDict in `agent.py`
- [x] Create `State` class inheriting from `TypedDict`:
  - `conversation`: list of types.Content
  - `reply`: str (the final answer text)
  - `steps`: list of step dicts
  - `ai_calls`: int (count of AI calls made)
  - `input_tokens`: int
  - `output_tokens`: int
  - `total_tokens`: int
  - `tool_results`: list of dicts with "name" and "data"

## Step 4: Implement the model_node function in `agent.py`
- [x] Define `async def model_node(state: State) -> State:` (renamed to avoid collision with ai_step/tool_step helpers)
- [x] Get tools from `await list_tools(session)` (session needs to be accessible, see Step 7)
- [x] Call the model: `result = await call_model(state["conversation"], tools)`
- [x] Append `result["content"]` to `state["conversation"]`
- [x] Increment `state["ai_calls"]` by 1
- [x] Update token counters by adding `result["usage_metadata"]` values
- [x] Append `ai_step(state["ai_calls"], result)` to `state["steps"]`
- [x] If `result["text"]` is not empty, set `state["reply"]` to it
- [x] Return the updated state

## Step 5: Implement the tools_node function in `agent.py`
- [x] Define `async def tools_node(state: State) -> State:` (renamed to avoid collision with tool_step helper)
- [x] Get the last message in conversation (the model's latest reply)
- [x] Extract tool_calls from that Content's parts
- [x] For each tool call:
  - Measure start time
  - Call `result = await call_tool(session, call.name, call.args, asker_id)` (wrapped in try/except to catch errors)
  - Measure duration
  - Append `tool_step(call.name, result, seconds)` to `state["steps"]` (using the imported helper)
  - Append `{"name": call.name, "data": result}` to `state["tool_results"]`
  - Collect `(call, result)` tuple for tool_reply
- [x] Append `tool_reply(calls_and_results)` to `state["conversation"]`
- [x] Return the updated state

## Step 6: Implement the routing edge function in `agent.py`
- [x] Define `def route_after_model(state: State) -> str:`
- [x] Check if `state["ai_calls"] >= MAX_AI_CALLS`: return `END`
- [x] Get the last message from conversation
- [x] Check if it has any tool_calls (look for FunctionCall parts): if none, return `END`
- [x] Otherwise return `"tools"`

## Step 7: Implement the main answer function in `agent.py`
- [x] Define `async def answer(session: ClientSession, text: str, asker_id: str) -> dict:`
- [x] Define `model_node` and `tools_node` as nested functions inside `answer()` so they can access `session` and `asker_id` from the outer scope
- [x] Initialize the state dict with:
  - `conversation`: `[types.Content(role="user", parts=[types.Part(text=text)])]`
  - `reply`: `""`
  - `steps`: `[]`
  - `ai_calls`: `0`
  - `input_tokens`, `output_tokens`, `total_tokens`: `0`
  - `tool_results`: `[]`
- [x] Build the StateGraph:
  - Create `graph = StateGraph(State)`
  - Add nodes: `graph.add_node("model", model_node)`, `graph.add_node("tools", tools_node)`
  - Set entry point: `graph.set_entry_point("model")`
  - Add conditional edge: `graph.add_conditional_edges("model", route_after_model, {"tools": "tools", END: END})`
  - Add edge from tools to model: `graph.add_edge("tools", "model")`
  - Compile: `app = graph.compile()`
- [x] Invoke the graph: `final_state = await app.ainvoke(initial_state)`
- [x] Return the final state dict (LangGraph returns it with all keys)

## Step 8: Verify the implementation
- [x] Run `uv run pytest tests/test_module3b.py` and check all tests pass
- [x] Run the three ask.py commands from success criteria
- [x] Run `uv run check.py` and verify all checks pass

