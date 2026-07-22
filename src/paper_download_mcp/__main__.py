"""CLI entry point: run the MCP server over stdio (default)."""
from __future__ import annotations

import sys


def main() -> None:
    transport = "stdio"
    if len(sys.argv) > 1 and sys.argv[1] in ("stdio", "streamable_http"):
        transport = sys.argv[1]
    from .server import mcp_app

    mcp_app.run(transport=transport)


if __name__ == "__main__":
    main()
