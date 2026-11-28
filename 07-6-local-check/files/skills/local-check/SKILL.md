---
name: local-check
description: Check a fresh YTI-MCP checkout on Windows, macOS or Linux. Install it, run its offline suite, launch the stdio server and verify a read-only MCP call.
---

# Local check

From the repository root in an activated Python 3.11+ virtual environment, run each step in order. See [[sdlc-requirements]]. Use the same Python interpreter for all three commands.

| Step | Command | Evidence |
|---|---|---|
| Install | `python -m pip install -e ".[dev]"` | Successful installation |
| Offline suite | `python -m pytest` | Exit code and pass count |
| Start and fetch | `python scripts/check_stdio.py` | Successful MCP initialization followed by a successful read of fixtureVid1 |

The probe starts a fixture-mode child process with synthetic data, even when the parent shell uses live mode. It closes the child at the end. Report PASS, FAIL or SKIPPED for each step, the first failing command and its diagnostic. Keep API keys and environment dumps out of the report.
