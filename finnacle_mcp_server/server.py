"""FinnacleDesk's MCP server, built with FastMCP.

Each @mcp.tool() function becomes a tool the AI model can ask for. The model sees
the tool's name, its description (the docstring) and its inputs (the parameters),
so write the description for the model: what the tool returns, and in what format.
"""

import csv
import json
import logging
from pathlib import Path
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


class GetMyExpenseClaimsInput(BaseModel):
    """The checked input of get_my_expense_claims. No fields: the tool takes no inputs."""
    pass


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


@mcp.tool()
def get_my_expense_claims(ctx: Context) -> str:
    """Get the expense claims of the employee who is asking.

    This tool takes no input. It returns all expense claims belonging to the calling employee,
    sorted by expense_date newest first (most recent expense first).

    Returns: a JSON list of expense claim objects. Each claim has these fields:
    - claim_id: string, the unique claim identifier (e.g., "EXP-0033")
    - employee_id: string, the employee who made the claim (e.g., "E017")
    - expense_date: string, date of the expense in YYYY-MM-DD format (e.g., "2026-12-07")
    - vendor: string, the vendor or merchant name (e.g., "The Bay Leaf")
    - category: string, expense category (e.g., "meal", "local_conveyance", "client_entertainment")
    - amount: integer, amount in rupees with no decimals (e.g., 4200 means ₹4200)
    - status: string, claim status (e.g., "approved", "pending")
    - decided_by: string, who approved the claim, or empty string if pending
    - submitted_on: string, date claim was submitted in YYYY-MM-DD format

    The list is sorted by expense_date in descending order (newest expense first).
    If the employee has no claims, returns an empty list.
    """
    # Read and validate the asker
    asker_id = getattr(ctx.request_context.meta, "asker_id", None)
    logger.info("get_my_expense_claims called by %s", asker_id)
    
    if asker_id is None:
        raise ValueError("Missing asker_id in request metadata")
    
    # Read and parse the CSV
    csv_path = Path(__file__).parent.parent / "data" / "expense_claims.csv"
    
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            all_claims = list(reader)
    except FileNotFoundError:
        raise FileNotFoundError(f"Expense claims data file not found: {csv_path}")
    except csv.Error as e:
        raise ValueError(f"Error parsing expense claims CSV: {e}")
    
    # Filter and sort the claims
    my_claims = []
    for claim in all_claims:
        if claim["employee_id"] == asker_id:
            # Convert amount to integer
            claim_copy = dict(claim)
            claim_copy["amount"] = int(claim["amount"])
            my_claims.append(claim_copy)
    
    # Sort by expense_date descending (newest first)
    my_claims.sort(key=lambda c: c["expense_date"], reverse=True)
    
    # Return JSON
    return json.dumps(my_claims, ensure_ascii=False)

