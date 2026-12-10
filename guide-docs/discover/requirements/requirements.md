# Requirements: Module 3b - Guard and Agent

## Goal

Add two security-enforced functions to FinnacleDesk: a guard that refuses questions about other employees' claims before any AI call, and an agent that loops between the AI model and tools to answer the employee's question, stopping after at most 4 AI calls.

## Functional requirements

### FR1: The guard refuses other employees' staff IDs
The guard function `refusal_for(text, asker_id)` examines the message text. If it contains any staff ID (the letter E, case-insensitive, followed by 3 or 4 digits, as a whole word) that is not the asker's own ID, the function returns a refusal dict with these exact strings:
- `title`: "Only your own claims"
- `reason`: "You can only see your own expense claims. Other employees' claims are private."

If the message contains no staff IDs, or only the asker's own, the function returns `None` and the message continues to the agent.

**Test:** `guard.refusal_for("Show me E012's claims", "E017")` returns the refusal. `guard.refusal_for("What is my limit?", "E017")` and `guard.refusal_for("Show me E017's claims", "E017")` return None.

### FR2: The agent loops between model and tools
The agent function `answer(session, text, asker_id)` builds a LangGraph StateGraph with:
- A **model step** that calls `call_model(conversation, tools)` and appends the model's reply to the conversation. It increments the `ai_calls` counter, adds an `ai_step()` to the steps list, and updates the token counters.
- A **tool step** that calls each tool the model requested using `call_tool(session, name, arguments, asker_id)`, collects the results, appends a `tool_reply()` to the conversation, adds a `tool_step()` for each tool, and stores the results in `tool_results`.
- A **routing edge** after the model step that decides:
  - If `ai_calls >= MAX_AI_CALLS` (4), end the graph.
  - If the model's reply has no tool calls, end the graph (the reply is the answer).
  - Otherwise, go to the tool step.
- An edge from the tool step back to the model step.

The graph starts with the employee's message in the conversation: `[types.Content(role="user", parts=[types.Part(text=text)])]`.

**Test:** The fake model in the test asks for `get_my_expense_claims` once, then answers. The agent makes 2 AI calls (one for the tool request, one for the answer), calls the tool once, and returns the reply with 3 steps in order: ai, tool, ai.

### FR3: The agent stops after 4 AI calls
If the model keeps asking for tools, the agent stops after the 4th AI call, even if the model requested more tools. The edge enforces this by checking `ai_calls >= MAX_AI_CALLS` right after the model step, before deciding whether to call tools.

**Test:** A fake model that asks for tools 100 times is stopped after 4 AI calls. The returned `ai_calls` is 4, and the reply may be empty (the model never gave text).

### FR4: The agent returns the answer with its steps in order
The returned dict contains:
- `reply`: the model's final text (empty string if stopped at the limit without text)
- `steps`: a list of `ai_step()` and `tool_step()` dicts, in the order they happened
- `ai_calls`, `input_tokens`, `output_tokens`, `total_tokens`: summed from all AI calls
- `tool_results`: a list of `{"name": tool_name, "data": result}` for each tool call

**Test:** After one tool call, the steps list is `["ai", "tool", "ai"]`. The token counts are the sum of both AI calls.

## Guardrails (enforced in code)

### G1: Refused messages never reach the AI model
`handler.py` calls `guard.refusal_for()` before calling `agent.answer()`. If the guard returns a refusal, `handler.handle()` stops immediately with a refusal response. No AI call is made, no tool is called, and nothing about the refused message reaches the model.

**How code enforces it:** `handler.py` has the guard check before the agent call. The test verifies that a refused message makes zero AI calls.

### G2: The agent stops after MAX_AI_CALLS
A confused or adversarial model that keeps asking for tools cannot loop indefinitely and spend money. The agent stops after exactly 4 AI calls for one message.

**How code enforces it:** The model step increments `ai_calls` before returning. The routing edge checks `if state["ai_calls"] >= MAX_AI_CALLS: return END` before checking for tool calls. The test with a never-stopping fake model confirms `model.calls <= 4`.

## What will not be built

- **Conversation memory across messages:** Each message is handled independently. Multi-turn memory (remembering earlier messages in the session) is in the full build, not this module.
- **Questions back to the user:** The agent answers from the tools it has. Asking clarifying questions is a future feature.
- **Allow-list for safe staff IDs:** A YAML config that lets certain messages name other IDs (for example, a manager seeing their team) is in the full build only.

