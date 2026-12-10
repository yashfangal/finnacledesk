"""Calls get_my_expense_claims through MCP, as the desk will, and prints the result.

Usage: uv run tools_check.py --as E017
"""

import argparse
import json

from mcp_runtime import call_tool, run_with_mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Call the claims tool as one employee.")
    parser.add_argument("--as", dest="asker", required=True, help="the employee ID who is asking, for example E017")
    asker = parser.parse_args().asker

    claims = run_with_mcp(lambda session: call_tool(session, "get_my_expense_claims", {}, asker))
    print(f"Claims for {asker}: {len(claims)}")
    print(json.dumps(claims, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
