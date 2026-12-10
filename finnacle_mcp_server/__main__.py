"""Starts the MCP server over stdio: `python -m finnacle_mcp_server`.

Standard output carries the MCP protocol between the desk and this server, so
all logging goes to standard error. A single print() here breaks the connection.
"""

import logging
import sys

logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

if __name__ == "__main__":
    from finnacle_mcp_server.server import mcp

    mcp.run()  # stdio is FastMCP's default transport
