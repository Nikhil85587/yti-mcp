"""Developer CLI (SRS Section 3.1): yti auth | serve | quota | purge."""

from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yti", description="YouTube Video Intelligence MCP")
    sub = parser.add_subparsers(dest="command", required=True)

    auth = sub.add_parser("auth", help="sign in, sign out, or show sign-in status")
    auth.add_argument("action", choices=["login", "logout", "status"])
    sub.add_parser("serve", help="start the MCP server over stdio")
    sub.add_parser("quota", help="show today's quota usage")
    sub.add_parser("purge", help="delete all local cache, proposals and tokens")

    args = parser.parse_args(argv)

    if args.command == "serve":
        from yti_mcp.server import run

        run()
        return 0
    if args.command == "quota":
        from yti_mcp.server import budget

        print(json.dumps(budget.status(), indent=2))
        return 0

    print(f"'yti {args.command}' is not implemented yet.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
