# Code Generation Plan - Module 2: RAG over the Handbook

## Step 1: Implement `split_into_rules()` in build_index.py
- [x] Read the existing function signature and docstring
- [x] Use `RULE_ID_PATTERN.finditer(text)` to find all rule heading matches
- [x] Convert matches to list to access them by index
- [x] Loop through matches with enumeration to get current and next positions
- [x] For each match:
  - Extract rule_id from group(1) and title from group(2)
  - Calculate text start position: `match.end()` (end of heading)
  - Calculate text end position: `next_match.start()` if exists, else `len(text)` (end of handbook)
  - Extract text slice and strip trailing/leading whitespace
  - Build full_content as f-string: `f"{rule_id} {title}\n\n{text}"`
  - Append dict with all four fields to results list
- [x] Return the list of rule dicts
- [x] Verify function works with simple print test

## Step 2: Implement `search()` in handbook_search.py
- [x] Read the existing function signature and docstring
- [x] Call `embed_question(question)` to get query vector
- [x] Call `open_collection()` to get Chroma collection
- [x] Call `collection.query()` with:
  - `query_embeddings=[vector]` (list containing the vector)
  - `n_results=TOP_K` (the constant from module top)
- [x] Extract from query result:
  - `ids[0]` - list of rule IDs
  - `distances[0]` - list of distances
  - `metadatas[0]` - list of metadata dicts
- [x] Build passages list by zipping ids, distances, metadatas together
- [x] For each (rule_id, distance, metadata):
  - Calculate score: `max(0, min(1, 1 - distance))`
  - Build passage dict with: rule_id, title, text, source (from metadata), score
- [x] Return passages list (already in best-first order from Chroma)
- [x] Verify function works with simple test

## Step 3: Implement `found_rule_ids()` in handbook_search.py
- [x] Read the existing function signature and docstring
- [x] Use `RULE_ID.findall(reply)` to extract all rule IDs from reply text
- [x] Build set of valid rule IDs from passages: `{p["rule_id"] for p in passages}`
- [x] Filter found IDs to keep only those in valid set
- [x] Deduplicate while preserving order using dict.fromkeys() trick or manual loop
- [x] Return filtered list
- [x] Verify function works with simple test

## Step 4: Run tests
- [x] Run `uv run pytest tests/test_module2.py -v`
- [x] Verify all non-live tests pass
- [x] If any test fails, debug and fix before proceeding

## Step 5: Build the index
- [x] Run `uv run build_index.py`
- [x] Verify output ends with "Rules indexed: 12"
- [x] Verify no errors during download, cleaning, splitting, embedding, or storing

## Step 6: Manual test 1 - Real rule citation
- [x] Run `uv run ask.py "What is my meal limit?" --as E012`
- [x] Verify response includes FIN-001 in reply text
- [x] Verify citations list contains FIN-001
- [x] Verify citations list contains only rules mentioned in the reply

## Step 7: Manual test 2 - Fake rule filtering
- [x] Run `uv run ask.py "What does rule FIN-099 say?" --as E012`
- [x] Verify no citation appears for FIN-099 (since it doesn't exist in handbook)
- [x] Verify confidence level is "unsure" or similar

## Step 8: Run check.py
- [x] Run `uv run check.py`
- [x] Verify all checks pass, especially the handbook index check
- [x] If any check fails, fix before marking complete

## Completion Criteria
All checkboxes above must be ticked, with real output captured for Steps 4-8 to include in the test report.
