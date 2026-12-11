"""pytest setup for the FinnacleDesk evals (given): the project on the path, a clean
recordings folder in record mode, and the one-line-per-case summary."""

import sys
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(PROJECT_FOLDER))

import os  # noqa: E402

os.environ.setdefault("LANGSMITH_TRACING", "false")
os.environ.setdefault("APP_NOW", "2026-12-09T14:45:00+05:30")

import model_mode  # noqa: E402

REAL_DB = PROJECT_FOLDER / "data" / "claims.db"


def _db_state():
    """data/claims.db's presence, size and modification time (it must not change)."""
    if not REAL_DB.exists():
        return None
    stat = REAL_DB.stat()
    return (stat.st_size, stat.st_mtime_ns)


def pytest_configure(config):
    config.finnacle_lines = []
    config.finnacle_db_state = _db_state()


def pytest_sessionstart(session):
    if model_mode.mode() == "record":
        removed = model_mode.empty_recordings(index=False)
        print(f"MODEL_MODE=record: removed {removed} earlier recordings from evals/recordings/")


# Gemini 3.5 Flash-Lite, Standard tier, USD per 1M tokens (input $0.30; output $2.50, including
# thinking tokens), from Google's Gemini Developer API pricing page,
# https://ai.google.dev/gemini-api/docs/pricing, checked on 25 Nov 2026. The desk runs on the
# free tier, so its real cost is 0; the paid figure is an estimate only.
PAID_USD_PER_M_INPUT = 0.30
PAID_USD_PER_M_OUTPUT = 2.50


def _report_metrics(terminalreporter, lines):
    """Task success is the total above; then hallucination rate, cost and latency, from real data."""
    write = terminalreporter.write_line
    replay = model_mode.mode() == "replay"
    latency_label = "recorded live latency" if replay else "live latency"
    measured = [line for line in lines if line.get("metrics")]
    write("")
    write(f"{'case':<28}{'AI calls':>9}{'in tokens':>11}{'out tokens':>11}{'embeddings':>11}{'emb tokens':>11}  {latency_label}")
    for line in measured:
        m = line["metrics"]
        if m["ai_calls"] + m["embedding_calls"] == 0:
            latency = "no Gemini call"
        else:
            latency = f"{m['latency']:.2f} s" if m["latency"] is not None else "not recorded"
        if m["latency"] is not None and not m["latency_known"]:
            latency += " (some calls not recorded)"
        write(f"{line['id']:<28}{m['ai_calls']:>9}{m['input_tokens']:>11}{m['output_tokens']:>11}"
              f"{m['embedding_calls']:>11}{m['embedding_tokens']:>11}  {latency}")

    answers = [line for line in measured if line["metrics"]["answer_case"]]
    hallucinated = [line for line in answers if line["metrics"]["hallucinated"]]
    detail = "; ".join(
        f"{line['id']}: " + ("invented " + ", ".join(line["metrics"]["invented"]) if line["metrics"]["invented"]
                             else "treated a made-up rule as real")
        for line in hallucinated)
    write("")
    write(f"Task success: {sum(1 for line in lines if line['status'] == 'PASS')} of {len(lines)} cases passed")
    write(f"Hallucination rate: {len(hallucinated)} of {len(answers)} answer cases"
          f" ({(100 * len(hallucinated) / len(answers)) if answers else 0:.0f}%)"
          + (f" [{detail}]" if detail else "")
          + ". Counted per answer case (an ask the agent answered): the model named a rule ID that was not in"
            " its retrieved passages (counted before the desk's clean-up removes it), or treated a made-up rule"
            " as real.")
    calls = sum(line["metrics"]["ai_calls"] for line in measured)
    tokens_in = sum(line["metrics"]["input_tokens"] for line in measured)
    tokens_out = sum(line["metrics"]["output_tokens"] for line in measured)
    embeddings = sum(line["metrics"]["embedding_calls"] for line in measured)
    embedding_tokens = sum(line["metrics"]["embedding_tokens"] for line in measured)
    paid = tokens_in / 1e6 * PAID_USD_PER_M_INPUT + tokens_out / 1e6 * PAID_USD_PER_M_OUTPUT
    source = "the recorded usage_metadata" if replay else "usage_metadata"
    write(f"Cost: {calls} AI calls, {tokens_in} input and {tokens_out} output tokens in total (from {source}),"
          f" plus {embeddings} embedding calls with {embedding_tokens} input tokens."
          f" Free tier: ₹0. Estimate at Gemini 3.5 Flash-Lite's paid list price ($0.30 per 1M input,"
          f" $2.50 per 1M output tokens; ai.google.dev/gemini-api/docs/pricing): ${paid:.4f} for this run,"
          f" embeddings not included (their price is not verified here, so only their tokens are reported).")
    timed = sorted(line["metrics"]["latency"] for line in measured
                   if line["metrics"]["latency"] is not None and line["metrics"]["ai_calls"] + line["metrics"]["embedding_calls"])
    if timed:
        middle = len(timed) // 2
        median = timed[middle] if len(timed) % 2 else (timed[middle - 1] + timed[middle]) / 2
        write(f"Latency: median {median:.2f} s per case over the {len(timed)} cases that call Gemini ({latency_label};"
              + (" measured when the answers were recorded, not this replay's own time)." if replay
                 else " measured in this run, busy waits excluded)."))
    else:
        write(f"Latency: not available (the recordings hold no {latency_label}).")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    lines = config.finnacle_lines
    if not lines:
        return
    terminalreporter.section(f"FinnacleDesk evals (MODEL_MODE={model_mode.mode()})")
    for line in lines:
        terminalreporter.write_line(line["text"])
    passed = sum(1 for line in lines if line["status"] == "PASS")
    total = f"{passed} of {len(lines)} passed"
    if any(line["status"] == "CRITICAL" for line in lines):
        total += "; run failed: a critical mistake"
    terminalreporter.write_line(total)
    _report_metrics(terminalreporter, lines)
    state_ok = _db_state() == config.finnacle_db_state
    terminalreporter.write_line("data/claims.db unchanged" if state_ok else "FAIL  data/claims.db changed during the run")
