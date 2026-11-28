# Keyur — implementation handoff

Prepared from GitHub main at 86024a24f309e620239545e7cf880340045cd449. Extract this ZIP outside the repository. The numbered .patch files contain the changes to apply. Each matching files/ folder is the readable snapshot for that patch. Keep this guide, the ZIP and snapshots outside the repo.

## Team merge order

1. Nikhil: #13 — oauth (`feat/13-oauth`)
2. Nikhil: #7 — public-cache (`feat/7-public-cache`)
3. Yashaswini: #10 — recommendations (`feat/10-recommendations`)
4. Yashaswini: #11 — engagement-analysis (`feat/11-engagement-analysis`)
5. Keyur: #12 — playlist-proposal (`feat/12-playlist-proposal`)
6. Keyur: #17 — video-to-playlist (`skill/17-video-to-playlist`)
7. Keyur: #6 — local-check (`skill/6-local-check`)
8. Yashaswini: #5 — second-brain-skills (`skill/5-second-brain`)
9. Nikhil: #3 — architecture (`docs/3-architecture`)
10. Nikhil: #28 — mcp-resources (`feat/28-mcp-resources`)

Each patch was generated on top of the preceding numbered patch. Wait for the previous PR to merge, then update main. If main changes independently, use git apply --check and review conflicts before staging.

## Your branches

### #12: playlist-proposal

Replace PATCH_PATH with the absolute path to the extracted patch. From your own clean clone:

```sh
git switch main
git pull --ff-only
git switch -c feat/12-playlist-proposal
git apply --check "PATCH_PATH/05-12-playlist-proposal.patch"
git apply --index "PATCH_PATH/05-12-playlist-proposal.patch"
git diff --cached --stat
git diff --cached
git commit -m "playlist proposal (#12)"
git push -u origin feat/12-playlist-proposal
```

### #17: video-to-playlist

Replace PATCH_PATH with the absolute path to the extracted patch. From your own clean clone:

```sh
git switch main
git pull --ff-only
git switch -c skill/17-video-to-playlist
git apply --check "PATCH_PATH/06-17-video-to-playlist.patch"
git apply --index "PATCH_PATH/06-17-video-to-playlist.patch"
git diff --cached --stat
git diff --cached
git commit -m "video to playlist (#17)"
git push -u origin skill/17-video-to-playlist
```

### #6: local-check

Replace PATCH_PATH with the absolute path to the extracted patch. From your own clean clone:

```sh
git switch main
git pull --ff-only
git switch -c skill/6-local-check
git apply --check "PATCH_PATH/07-6-local-check.patch"
git apply --index "PATCH_PATH/07-6-local-check.patch"
git diff --cached --stat
git diff --cached
git commit -m "local check (#6)"
git push -u origin skill/6-local-check
```

Review the actual diff, run the repository checks in AGENTS.md, and confirm your own Git identity before committing. Open a PR to main, mention the issue, disclose AI assistance and request a human review. Link actual PR numbers in the traceability record once assigned. Only close issues after outstanding acceptance tests and required evidence are complete. Changes to provider interfaces require review by both teams.

The architecture (#3) and Second Brain skill (#5) push owners above are proposed because the GitHub issues have no individual assignee. Keyur owns the local-check push with Nikhil as collaborator. No stage review, live authorization, release tag, demo or skill evaluation result is claimed here.
