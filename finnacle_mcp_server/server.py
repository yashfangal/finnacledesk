"""FinnacleDesk's MCP server, built with FastMCP.

Each @mcp.tool() function becomes a tool the AI model can ask for. The model sees
the tool's name, its description (the docstring) and its inputs (the parameters),
so write the description for the model: what the tool returns, and in what format.
"""

import json
import logging
from typing import Annotated

from dotenv import load_dotenv
from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, Field

import handbook_search

load_dotenv()  # this server runs in its own process, so it loads .env itself
logger = logging.getLogger(__name__)

mcp = FastMCP("finnacle")


def asker_id_from(ctx: Context) -> str | None:
    """Who is asking. The desk puts it in the request's _meta; the model never sees it.

    _meta is an object, not a dictionary, so read it with getattr().
    """
    return getattr(ctx.request_context.meta, "asker_id", None)


class SearchHandbookInput(BaseModel):
    """The checked input of search_handbook."""
    question: str = Field(min_length=1, max_length=500)


@mcp.tool()
def search_handbook(
    question: Annotated[str, Field(min_length=1, max_length=500,
                                   description="The Finance policy question, as plain text of 1 to 500 characters.")],
    ctx: Context,
) -> str:
    """Search the FinWorks Finance Policy handbook.

    Input: question, plain text of 1 to 500 characters, for example "What is the meal limit for Grade 3?".
    Returns: a JSON list of up to 5 passages, best match first. Each passage has rule_id
    (for example FIN-001), title, text, source, and score (0 to 1). Cite rule IDs only from these passages.
    """
    logger.info("search_handbook called by %s", asker_id_from(ctx))
    checked = SearchHandbookInput(question=question)
    return json.dumps(handbook_search.search(checked.question), ensure_ascii=False)


# Module 3a: add the get_my_expense_claims tool below this line.

import claims_store

# Readable words for each status, so employees never see internal codes
STATUS_WORDS = {"approved": "approved", "refused": "refused", "pending": "pending",
                "manager_review": "waiting for your manager's review"}


class NoInput(BaseModel):
    """get_my_expense_claims takes no input: the model must have no way to name an employee."""
    model_config = {"extra": "forbid"}


@mcp.tool()
def get_my_expense_claims(ctx: Context) -> str:
    """Get the expense claims of the employee who is asking.

    Input: none. Pass an empty object. The desk supplies who is asking; never pass an employee ID.
    Returns: a JSON list of that employee's claims, newest expense_date first (an empty list if
    there are none). Each claim has claim_id (for example EXP-0033), employee_id, expense_date
    (YYYY-MM-DD), vendor, category, amount (in rupees), status, decided_by, submitted_on
    (YYYY-MM-DD), and status_words: the status in plain words. Use status_words when you tell
    the employee a claim's status. A claim's status changes over time, so call this tool again
    for every question about the employee's claims.
    """
    asker_id = asker_id_from(ctx)
    logger.info("get_my_expense_claims called by %s", asker_id)
    if not asker_id:
        raise ValueError("No asker in the request's _meta: the desk must send asker_id.")
    NoInput()
    claims = claims_store.get_claims_for(asker_id)  # from Module 4, the claims database
    for claim in claims:
        claim["status_words"] = STATUS_WORDS.get(claim["status"], claim["status"])
    return json.dumps(claims, ensure_ascii=False)
