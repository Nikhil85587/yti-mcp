---
type: research
created: 2026-11-21
related: "docs/srs/SRS.docx, section 4.5"
author: Kulkarnikeyur
tags: [skill, agent-skill, video-to-playlist, orchestration, testing]
requirement: [SK-1, FR-1, FR-5, FR-8]
---

# SK-1 `video-to-playlist` Agent Skill

## Purpose

One product workflow from a single video: **summarise → find similar → propose playlist →
confirm → create → analyse**. The skill orchestrates existing tools; it holds no YouTube
logic of its own and must never bypass the confirmation gate.

## Required steps (from project statement §3)

1. **Summarise** the seed video (FR-8, `get_video_details`).
2. **Find similar videos** (FR-1, `find_similar_videos`).
3. **Propose a playlist** (`build_playlist_proposal`, FR-5) and **ask the user to confirm**.
4. **Create** the playlist (`create_playlist`, FR-5) — only after explicit confirmation.
5. **Show a short analysis** of the created playlist (duration, channels, topic spread).

## SKILL.md shape (agentskills.io format)

related: [[playlist-generation-and-creation]], [[metadata-only-video-summaries]], [[similar-video-ranking]], [[playlist-write-confirmation]]
