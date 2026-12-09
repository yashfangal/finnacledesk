# Requirements - Module 2: RAG over the Handbook

## Goal

Enable FinnacleDesk to answer Finance questions using the company handbook instead of Gemini's general knowledge. The desk searches the handbook for relevant rules, gives them to Gemini as context, and shows only real rule IDs as sources so the finance team can verify every answer.

## Functional Requirements

### FR1: Parse handbook into searchable rules
**Requirement:** The handbook splits into one passage per rule (12 rules total). Each passage contains the rule's ID (e.g., FIN-001), title (e.g., Meals), text (the full content from the end of its heading to the next rule heading, or to the end of the handbook, with trailing whitespace stripped), and full_content (formatted as `{rule_id} {title}\n\n{text}` for embedding).

**Test:** `test_the_handbook_splits_into_its_12_rules()` and `test_each_rule_has_its_id_title_and_text()` verify that all 12 rules parse correctly with no overlap between consecutive rules.

### FR2: Search by semantic similarity
**Requirement:** A search returns the TOP_K (5) handbook passages closest to the question by meaning, using Gemini embeddings and cosine similarity. Each passage includes its metadata (rule_id, title, text, source) plus a score from 0 to 1, where score = max(0, min(1, 1 - cosine_distance)). Results are ordered best-match-first.

**Test:** `test_the_closest_rule_comes_first()` and `test_passages_are_best_first_with_all_their_fields()` verify the ordering, score calculation, and presence of all required fields.

### FR3: Filter citations to real rules only
**Requirement:** The desk shows as sources only rule IDs that (a) Gemini's reply mentions AND (b) the search actually found. A hallucinated rule ID like FIN-099 never appears as a source. Rule IDs appear in the order the reply first mentions them, without duplicates.

**Test:** `test_only_rule_ids_the_search_found_are_kept()` and `test_a_made_up_rule_is_never_shown_as_a_source()` verify that made-up IDs are filtered out and only real matches are shown.

## Guardrails

### G1: No rule text spillover
**What must never happen:** One rule's text must not include the next rule's heading or content.

**How code enforces it:** The regex `RULE_ID_PATTERN` matches rule headings exactly. `split_into_rules()` captures text from the end of each heading to the start of the next rule heading (or to the end of the handbook for the last rule), ensuring clean boundaries.

**Test:** `test_each_rule_has_its_id_title_and_text()` checks that FIN-001's text contains "2,500" (from its own content) but not "FIN-003" (the next rule's ID).

### G2: Scores always in valid range
**What must never happen:** A search score outside [0, 1] would break confidence calculations and UI displays.

**How code enforces it:** Even if Chroma returns an unexpected distance value, the score is clamped using `max(0, min(1, 1 - distance))`.

**Test:** `test_the_closest_rule_comes_first()` asserts that the best match has `score > 0.99` (almost 1 for identical vectors), implicitly verifying the score is not above 1. All tests check `0.0 <= score <= 1.0`.

### G3: No hallucinated sources
**What must never happen:** The UI must never show a rule ID that the search didn't find, because the finance team needs to verify every citation.

**How code enforces it:** `found_rule_ids()` uses plain Python (no AI call) to extract rule IDs from the reply using the regex `RULE_ID` pattern, then filters the list to keep only IDs present in the passages list. The handler passes only these verified IDs to the UI as citations.

**Test:** `test_a_made_up_rule_is_never_shown_as_a_source()` confirms that when Gemini's reply mentions FIN-099 but the search only found FIN-001 and FIN-011, the citations list contains only ["FIN-001"].

## How Requirements are Tested

Each requirement maps to one or more locked tests in `tests/test_module2.py`:

- **FR1 (parsing):** Tests call `split_into_rules()` on the saved handbook and verify the count, structure, and boundaries.
- **FR2 (search):** Tests use a fake embedder and throwaway Chroma collection with known vectors to verify ordering and scoring.
- **FR3 (filtering):** Tests pass a reply with both real and fake IDs, verifying only real ones appear in the result.
- **Guardrails:** Each test implicitly enforces its guardrail by checking boundaries (G1), score ranges (G2), and ID filtering (G3).

Additionally, the success criteria require manual checks: running `build_index.py` to verify 12 rules are indexed, and running `ask.py` with two questions to confirm real rules are cited and fake ones are not.
