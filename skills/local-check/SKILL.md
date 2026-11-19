---
name: local-check
description: Confirm the YTI-MCP project works on this machine by building it, running the test suite against fixtures, starting the MCP server and calling one read-only tool, then reporting pass or fail per step (SK-2). Use after cloning, after pulling changes, or before a demo.
---

# local-check

Status: draft (Stage 2 deliverable). The commands below are planned and work once the server exists. Distilled from [[sdlc-requirements]].

Never call the live YouTube API unless the user explicitly passes a live flag (SK-2.1).
Works on Windows, macOS and Linux (SK-2.2).

| Step | Command | Pass when |
|---|---|---|
| 1. Build | `python -m pip install -e ".[dev]"` | exit code 0 |
| 2. Tests | `python -m pytest` | exit code 0 |
| 3. Start server | `python -m yti_mcp serve` (with `YTI_PROVIDER=fixture`) | process starts and waits on stdio |
| 4. Read-only fetch | call MCP tool `get_video_details` with `fixtureVid1` | `ok: true` |
| 5. Report | table with PASS or FAIL per step | the failing command's output is shown |
