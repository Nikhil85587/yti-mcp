# Stage 3 defect log

Record the affected requirement, observed behavior, fix and regression evidence for each significant defect (TQ-8). Local pass results below refer to the Stage 3 similarity worktree. Add the review PR and CI evidence when the fix merges.

| Defect | Requirement | Observed behavior and resolution | Regression evidence |
| --- | --- | --- | --- |
| Malformed URL produced a generic tool error | FR-1.1, FR-2.1, NFR-5, SEC-3 | The shared URL parser could raise `ValueError`, causing the MCP handlers to return `internal_error`. Both paths now return `invalid_input` with an actionable next step before any provider call. Fixed locally. | [MCP invalid-reference test](../tests/system/test_stage_3_similarity.py) failed in both tools before the fix and passed after it. |
| Unexpected provider error exposed its message in application logs | NFR-4, SEC-5 | A controlled fixture test found its synthetic private-data marker in an unexpected-error traceback. Logging now records the tool and exception type. The client receives the existing safe error envelope. Fixed locally. | [Log privacy regression](../tests/system/test_fixture_privacy.py) failed before the fix and passed after it. |
| OAuth logout retains local credentials when remote revocation fails | FR-6.5, SRS §4.6 | The [existing OAuth test](../tests/unit/test_oauth.py) expects local credentials to remain after a revocation error. The SRS requires local deletion and an explanation to the user. Fix and regression pending with the owner. [Issue #13](https://github.com/Nikhil85587/yti-mcp/issues/13) | Replace the current expectation with mocked revocation failure, local deletion, and a clear user-facing outcome. |
