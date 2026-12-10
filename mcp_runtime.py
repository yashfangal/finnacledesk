"""Runs one message's work with a fresh connection to the MCP server.

Why this file exists (each point broke an earlier build):
- main.py's chat route is `async def`, so an event loop is already running when
  handle() is called. asyncio.run() fails there. So the work runs in its own event
  loop, on a worker thread.
- An MCP session belongs to the event loop that opened it. Each message gets a new
  loop, so each message opens a new session; a session kept from an earlier
  message is dead.
- The tracing context is copied into the worker thread, so one message stays one
  LangSmith trace.
- The MCP server is a separate process. It gets this process's settings (env=),
  because by default only a few, such as PATH and HOME, are passed on.

You don't need to change this file.
"""

import asyncio
import contextvars
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Awaitable, Callable

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_FOLDER = Path(__file__).parent.absolute()
_pool = ThreadPoolExecutor(max_workers=4)


async def _with_session(work: Callable[[ClientSession], Awaitable[Any]]) -> Any:
    server = StdioServerParameters(
        command=sys.executable,  # the same Python the desk runs, on Windows and macOS alike
        args=["-m", "finnacle_mcp_server"],
        cwd=str(PROJECT_FOLDER),
        env=dict(os.environ),
    )
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return await work(session)


def _in_new_loop(work: Callable[[ClientSession], Awaitable[Any]]) -> Any:
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_with_session(work))
    finally:
        loop.close()


def _first_real_error(error: BaseException) -> BaseException:
    """The MCP library wraps errors in exception groups; return the error inside."""
    while isinstance(error, BaseExceptionGroup) and error.exceptions:
        error = error.exceptions[0]
    return error


def run_with_mcp(work: Callable[[ClientSession], Awaitable[Any]], timeout: float = 90) -> Any:
    """Run `work(session)` with a fresh MCP session, in its own event loop, and return its result.

    Safe to call from handle(), from ask.py and from tests. If the work fails, the real error
    is raised (for example "Unknown tool: get_my_expense_claims"), not the library's wrapper.
    """
    context = contextvars.copy_context()
    try:
        return _pool.submit(context.run, _in_new_loop, work).result(timeout=timeout)
    except BaseExceptionGroup as group:
        raise _first_real_error(group) from None


async def call_tool(session: ClientSession, name: str, arguments: dict, asker_id: str) -> Any:
    """Call one MCP tool, with who is asking in the request's _meta (never in the arguments).

    Returns the tool's JSON result as Python data. Raises RuntimeError if the tool failed.
    """
    result = await session.call_tool(name, arguments=arguments, meta={"asker_id": asker_id})
    text = result.content[0].text if result.content else ""
    if result.isError:
        raise RuntimeError(text or f"The tool {name} failed")
    return json.loads(text) if text else None
