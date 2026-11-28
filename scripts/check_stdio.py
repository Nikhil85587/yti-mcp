"""SK-2: launch a fixture-mode stdio server and read a known synthetic video."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters


async def check() -> None:
    fixtures = Path(__file__).resolve().parents[1] / "tests" / "fixtures"
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "yti_mcp", "serve"],
        env={"YTI_PROVIDER": "fixture", "YTI_FIXTURES_DIR": str(fixtures)},
    )
    async with asyncio.timeout(30), Client(server) as client:
        print("PASS: stdio server initialized")
        result = await client.call_tool("get_video_details", {"video": "fixtureVid1"})
        if result.is_error or not json.loads(result.content[0].text)["ok"]:
            raise RuntimeError("Fixture video lookup failed")
        print("PASS: get_video_details returned the fixture video")


if __name__ == "__main__":
    asyncio.run(check())
