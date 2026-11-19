---
type: ai-session
created: 2026-11-19
tags: [ai-session, setup, ci]
requirements: [SB-4, SE-6, TQ-5]
---

# AI session: repository and CI skeleton

**Goal:** Set up the GitHub repository for Stage 1 from the project statement, the SDLC document and the SRS: layout, CI, brain vault, skill stubs, issues and milestones.

**What was produced:**
- A Python 3.11 package `yti_mcp` with an MCP server (stdio) that registers every tool in SRS §3.3. Only `get_video_details` (FR-8) and `get_quota_status` (FR-7) work. The rest return `not_implemented`.
- A provider interface (SE-6) with a fixture provider for CI (TQ-5) and a stub live provider.
- Tested building blocks: URL/ID parsing (FR-1.1, FR-2.1), ISO 8601 durations, and the quota estimator with pre-call rejection (TQ-6).
- A CI workflow (lint, type check, tests on 3 OSes, SKILL.md and brain validation, secret scanning) and a scheduled live-test workflow.
- Five skill folders and this vault.

**What worked:** Deriving the folder layout and tool list straight from the SRS kept the skeleton traceable. See [[project-statement]] and [[sdlc-requirements]].

**What to watch:** Every line was AI-generated and must be reviewed by a human in a PR before the team relies on it. The brain-skill instructions are first drafts.
