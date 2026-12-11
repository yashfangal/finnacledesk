"""MODEL_MODE (Module 6): one switch for every Gemini call. Given: you don't need to change this file.

    live    call Gemini as normal (the default when MODEL_MODE is unset)
    record  call Gemini, and save each answer in evals/recordings/
    replay  never call Gemini; use the saved answers, and stop with a clear
            message (MissingRecording) when one is missing

The agent, the receipt reader, the handbook search (in the MCP server process)
and build_index.py all call Gemini through generate(), generate_async() or
embed() here. A recording is found by the stable text of its request only:
Gemini's random thought_signature, call IDs and the handbook search scores are
left out of the key. Recordings hold the response body only, never a key.
"""

import asyncio
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import errors, types

PROJECT_FOLDER = Path(__file__).parent.absolute()
RECORDINGS = PROJECT_FOLDER / "evals" / "recordings"
INDEX_RECORDINGS = RECORDINGS / "index"
MODES = ("live", "record", "replay")

BUSY_CODES = (429, 503)
BUSY_ATTEMPTS = 8
BUSY_FIRST_WAIT = 20
BUSY_MAX_WAIT = 120

# Response fields never saved: HTTP headers and values the SDK derives itself
DUMP_EXCLUDE = {"sdk_http_response", "parsed", "automatic_function_calling_history"}


class MissingRecording(RuntimeError):
    """Replay found no saved answer for this request."""


def mode() -> str:
    value = (os.environ.get("MODEL_MODE") or "live").strip().lower()
    if value not in MODES:
        raise SystemExit(f"MODEL_MODE must be live, record or replay, not {value!r}")
    return value


def _client() -> genai.Client:
    """A Gemini client, made only in live or record (replay needs no key)."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment")
    return genai.Client(api_key=api_key)


# --- The stable text of a request ---

def _canonical(value: Any) -> Any:
    """Function-response data without scores, and passage lists in rule_id order."""
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items() if k != "score"}
    if isinstance(value, list):
        items = [_canonical(v) for v in value]
        if items and all(isinstance(v, dict) and "rule_id" in v for v in items):
            items.sort(key=lambda v: str(v["rule_id"]))
        return items
    return value


def _part(part: Any) -> dict | None:
    if isinstance(part, str):
        return {"text": part}
    if getattr(part, "thought", None):
        return None  # the model's own thinking: generated, not part of the request's meaning
    if part.text is not None:
        return {"text": part.text}
    if part.function_call is not None:
        return {"function_call": {"name": part.function_call.name, "args": _canonical(part.function_call.args or {})}}
    if part.function_response is not None:
        return {"function_response": {"name": part.function_response.name,
                                      "response": _canonical(part.function_response.response or {})}}
    if part.inline_data is not None:
        return {"image_sha256": hashlib.sha256(part.inline_data.data or b"").hexdigest(),
                "mime_type": part.inline_data.mime_type}
    return None


def _messages(contents: Any) -> list[dict]:
    items = contents if isinstance(contents, list) else [contents]
    messages = []
    for item in items:
        if isinstance(item, types.Content):
            parts = [p for p in (_part(x) for x in (item.parts or [])) if p is not None]
            messages.append({"role": item.role or "user", "parts": parts})
        else:  # a loose string or Part
            part = _part(item)
            messages.append({"role": "user", "parts": [part] if part else []})
    return messages


def request_text(kind: str, model: str, contents: Any, config: Any) -> str:
    """The stable text of a request: what was asked, never what Gemini adds."""
    stable = {"kind": kind, "model": model, "contents": _messages(contents)}
    if config is not None:
        instruction = getattr(config, "system_instruction", None)
        if instruction is not None:
            stable["system_instruction"] = instruction if isinstance(instruction, str) else _messages(instruction)
        tools = getattr(config, "tools", None) or []
        names = [d.name for t in tools for d in (getattr(t, "function_declarations", None) or [])]
        if names:
            stable["tools"] = sorted(names)
        calling = getattr(getattr(config, "tool_config", None), "function_calling_config", None)
        if calling is not None:  # a call that must call a tool is a different request
            stable["function_calling"] = {"mode": str(calling.mode),
                                          "allowed": sorted(calling.allowed_function_names or [])}
        for field in ("response_mime_type", "task_type"):
            value = getattr(config, field, None)
            if value is not None:
                stable[field] = str(value)
    return json.dumps(stable, ensure_ascii=False, sort_keys=True)


def request_key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --- Recordings and the call log ---

def _folder(kind: str) -> Path:
    return INDEX_RECORDINGS if kind == "index" else RECORDINGS


def _tokens(response: Any) -> dict:
    """Input and output tokens from Gemini's own usage_metadata (embeddings report input only)."""
    usage = getattr(response, "usage_metadata", None)
    return {"input_tokens": getattr(usage, "prompt_token_count", None) or 0,
            "output_tokens": getattr(usage, "candidates_token_count", None) or 0}


def _log(kind: str, key: str, outcome: str, request: str = "", latency: float | None = None,
         response: Any = None) -> None:
    """One line per call, when FINNACLE_MODEL_LOG names a file (both processes write to it).

    latency is Gemini's own answer time in seconds: measured in live and record, and
    read back from the recording in replay (never the replay's own time).
    """
    path = os.environ.get("FINNACLE_MODEL_LOG")
    if not path:
        return
    line = {"kind": kind, "key": key, "outcome": outcome}
    if request:
        line["request"] = request
    if latency is not None:
        line["latency"] = latency
    if response is not None:
        line.update(_tokens(response))
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def _save(kind: str, key: str, text: str, response: Any, latency: float) -> None:
    folder = _folder(kind)
    folder.mkdir(parents=True, exist_ok=True)
    body = response.model_dump(mode="json", exclude_none=True, exclude=DUMP_EXCLUDE)
    record = {"kind": kind, "request": json.loads(text), "latency_seconds": latency, "response": body}
    (folder / f"{key}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _load(kind: str, key: str, text: str, response_type: type) -> Any:
    path = _folder(kind) / f"{key}.json"
    if not path.exists():
        _log(kind, key, "missing", text[:200])
        raise MissingRecording(
            f"No recording for this {kind} request (key {key[:12]}): {text[:200]}"
            " Run with MODEL_MODE=record to record it."
        )
    record = json.loads(path.read_text(encoding="utf-8"))
    response = response_type.model_validate(record["response"])
    _log(kind, key, "replayed", latency=record.get("latency_seconds"), response=response)
    return response


def empty_recordings(index: bool) -> int:
    """Delete the saved answers before recording again: index/ only, or everything but index/."""
    folder = INDEX_RECORDINGS if index else RECORDINGS
    removed = 0
    for path in folder.glob("*.json"):
        path.unlink()
        removed += 1
    return removed


# --- Waiting for a busy Gemini (record only) ---

def _busy_wait(error: Exception, attempt: int, wait: float) -> float | None:
    """Seconds to wait before trying again, or None if this is not a busy answer."""
    if not isinstance(error, errors.APIError) or error.code not in BUSY_CODES or attempt >= BUSY_ATTEMPTS:
        return None
    match = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', json.dumps(getattr(error, "details", None), default=str))
    seconds = float(match.group(1)) + 1 if match else wait
    print(f"Gemini is busy; waiting {seconds:.0f} s (attempt {attempt + 1} of {BUSY_ATTEMPTS})", file=sys.stderr, flush=True)
    return seconds


def _call_with_busy_retry(call):
    """Returns (response, seconds Gemini took for the attempt that answered; busy waits excluded)."""
    wait = BUSY_FIRST_WAIT
    for attempt in range(1, BUSY_ATTEMPTS + 1):
        start = time.perf_counter()
        try:
            response = call()
            return response, round(time.perf_counter() - start, 3)
        except Exception as e:
            seconds = _busy_wait(e, attempt, wait)
            if seconds is None:
                raise
            time.sleep(seconds)
            if seconds == wait:  # the fallback was used: double it for next time
                wait = min(wait * 2, BUSY_MAX_WAIT)


async def _call_with_busy_retry_async(call):
    wait = BUSY_FIRST_WAIT
    for attempt in range(1, BUSY_ATTEMPTS + 1):
        start = time.perf_counter()
        try:
            response = await call()
            return response, round(time.perf_counter() - start, 3)
        except Exception as e:
            seconds = _busy_wait(e, attempt, wait)
            if seconds is None:
                raise
            await asyncio.sleep(seconds)
            if seconds == wait:  # the fallback was used: double it for next time
                wait = min(wait * 2, BUSY_MAX_WAIT)


# --- The three calls ---

def generate(kind: str, model: str, contents: Any, config: Any) -> types.GenerateContentResponse:
    current = mode()
    text = request_text(kind, model, contents, config)
    key = request_key(text)
    if current == "replay":
        return _load(kind, key, text, types.GenerateContentResponse)
    client = _client()
    if current == "live":
        start = time.perf_counter()
        response = client.models.generate_content(model=model, contents=contents, config=config)
        _log(kind, key, "live", latency=round(time.perf_counter() - start, 3), response=response)
        return response
    response, latency = _call_with_busy_retry(lambda: client.models.generate_content(model=model, contents=contents, config=config))
    _save(kind, key, text, response, latency)
    _log(kind, key, "recorded", latency=latency, response=response)
    return response


async def generate_async(kind: str, model: str, contents: Any, config: Any) -> types.GenerateContentResponse:
    current = mode()
    text = request_text(kind, model, contents, config)
    key = request_key(text)
    if current == "replay":
        return _load(kind, key, text, types.GenerateContentResponse)
    client = _client()
    if current == "live":
        start = time.perf_counter()
        response = await client.aio.models.generate_content(model=model, contents=contents, config=config)
        _log(kind, key, "live", latency=round(time.perf_counter() - start, 3), response=response)
        return response
    response, latency = await _call_with_busy_retry_async(
        lambda: client.aio.models.generate_content(model=model, contents=contents, config=config))
    _save(kind, key, text, response, latency)
    _log(kind, key, "recorded", latency=latency, response=response)
    return response


def embed(kind: str, model: str, contents: Any, config: Any) -> types.EmbedContentResponse:
    current = mode()
    text = request_text(kind, model, contents, config)
    key = request_key(text)
    if current == "replay":
        return _load(kind, key, text, types.EmbedContentResponse)
    client = _client()
    if current == "live":
        start = time.perf_counter()
        response = client.models.embed_content(model=model, contents=contents, config=config)
        _log(kind, key, "live", latency=round(time.perf_counter() - start, 3), response=response)
        return response
    response, latency = _call_with_busy_retry(lambda: client.models.embed_content(model=model, contents=contents, config=config))
    _save(kind, key, text, response, latency)
    _log(kind, key, "recorded", latency=latency, response=response)
    return response
