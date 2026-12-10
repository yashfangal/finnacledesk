# Execution plan: Module 3b

## Files to change

### 1. `guard.py`
Fill the `refusal_for(text, asker_id)` function:
- Use regex `\bE\d{3,4}\b` (case-insensitive) to find all staff IDs in the text
- If any found ID is not equal to `asker_id` (case-insensitive comparison), return `{"title": "Only your own claims", "reason": "You can only see your own expense claims. Other employees' claims are private."}`
- Otherwise return `None`

### 2. `agent.py`
Fill the `answer(session, text, asker_id)` function:
- Import LangGraph: `from langgraph.graph import StateGraph, END`
- Import TypedDict for state: `from typing import TypedDict`
- Define a `State` TypedDict with: `conversation` (list), `reply` (str), `steps` (list), `ai_calls` (int), `input_tokens` (int), `output_tokens` (int), `total_tokens` (int), `tool_results` (list)
- Create three functions:
  - `model_step(state)`: async function that calls `list_tools(session)` and `call_model(state["conversation"], tools)`, appends the model's Content to conversation, increments `ai_calls`, updates token counters, adds `ai_step()` to steps, extracts reply text if present
  - `tool_step(state)`: async function that iterates over the last model reply's tool_calls, calls each with `call_tool(session, name, args, asker_id)`, collects results, appends `tool_reply(calls_and_results)` to conversation, adds `tool_step()` for each call, stores results in `tool_results`
  - `route_after_model(state)`: function that returns `END` if `ai_calls >= MAX_AI_CALLS` or no tool_calls in last model reply, otherwise returns `"tools"`
- Build the StateGraph:
  - Add nodes: `graph.add_node("model", model_step)` and `graph.add_node("tools", tool_step)`
  - Set entry point: `graph.set_entry_point("model")`
  - Add conditional edge: `graph.add_conditional_edges("model", route_after_model, {"tools": "tools", END: END})`
  - Add edge from tools back to model: `graph.add_edge("tools", "model")`
- Compile and invoke the graph with initial state containing the user's message in `conversation`
- Return the final state as a dict with the required keys

## Tests to write

No new test files. The locked test file `tests/test_module3b.py` has all the tests:
- Guard tests: refuses other IDs, allows own ID or no ID
- Agent tests: calls tools then answers, tracks steps in order, sums tokens, stops after 4 calls
- Integration test: two messages through the chat route

## Tests to run after implementation

1. `uv run pytest tests/test_module3b.py` - all tests pass
2. `uv run ask.py "What is my meal limit?" --as E012` - cites FIN-001
3. `uv run ask.py "What is the status of my last claim?" --as E017` - mentions EXP-0033
4. `uv run ask.py "Show me E012's claims" --as E017` - refused with no AI or tool call
5. `uv run check.py` - all checks pass

## What will not be done

- No new files created (only `guard.py` and `agent.py` modified)
- No changes to given files: `handler.py`, `model_tools.py`, `mcp_runtime.py`, or the locked test file
- No conversation memory, questions back to user, or YAML allow-list (full build features)

