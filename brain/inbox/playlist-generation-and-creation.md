---
type: research
created: 2026-11-21
related: "[[FR-5 Constraint Satisfaction & Duration Parsing]] , [[SK-1 video-to-playlist Workflow]]"
tags: [fr-5, playlist, confirmation-gate, oauth, quota]
author: Kulkarnikeyur
requirement: [FR-5, FR-5.6, FR-5.7]
---

# FR-5 Playlist Generation & Creation — Proposal Lifecycle

## Question

If the user changes one video after reviewing a playlist proposal, can the old proposal ID
and its approval still authorise `create_playlist`? (FR-5.6–5.7)

## Answer (short)

**No.** A proposal ID is bound to one _immutable_ proposal snapshot. Any edit after
`build_playlist_proposal` — adding, removing, or reordering a video — **invalidates** the
proposal. The client must call `build_playlist_proposal` again, show the new list, and obtain
a fresh confirmation before `create_playlist` will run.

## Why this is the correct design

- **Confirmation gate (FR-5.7):** the user approves an _exact list_, not "some playlist on
  this topic". If the list can mutate after approval, approval is meaningless.
- **Prompt-injection defence (TQ-4 / Security):** untrusted video metadata must not be able
  to steer creation past the user's confirmation. A proposal hash that covers every field
  (video IDs **and order**) means injected content that swaps a video changes the hash and
  the gate rejects the call.
- **Idempotency:** replaying an approved `create_playlist` call must not create duplicate
  playlists (see [[Idempotency keys and the audit log]]).

## Proposed mechanism

1. `build_playlist_proposal` returns `proposal_id` (UUIDv7) + the candidate list
   (video IDs, titles, durations, total runtime) + a `proposal_hash`
   (SHA-256 over canonical JSON: ordered video IDs, total duration, constraints echo).
2. Proposal row persisted in SQLite (`proposals` table): id, hash, user_id, created_at,
   expiry (e.g. 30 min), state = `pending | approved | consumed | expired | invalidated`.
3. User edits (add/remove/reorder) in the client → client calls
   `build_playlist_proposal` again → new id + hash, old proposal set to `invalidated`.
4. `create_playlist(proposal_id, proposal_hash)`:
   - reject if state ≠ `approved`, expired, or hash mismatch (→ `PROPOSAL_STALE` error);
   - create playlist + `playlistItems.insert` (quota: 50 + 50×N units);
   - mark `consumed` on success (idempotent replays return the same playlist ID, no re-write).

## Why it matters for YTI-MCP?

- **This is the only write path in the whole product.** FR-1 to FR-4 and FR-8 are read-only;
  `create_playlist` is the single operation that mutates the user's YouTube account. Getting
  proposal binding wrong is therefore the highest-consequence defect in YTI-MCP — it fails
  FR-5.6–5.7 directly and endangers the Stage 4 live demo.
- **CON-2 / TQ-6 quota is consumed on failure.** `playlists.insert` (50) plus
  `playlistItems.insert` (50 × N) are expensive units. A stale or replayed call that still
  reaches the API wastes the 10,000/day budget shared across four installations; rejecting
  on hash mismatch **before any API call** is exactly what TQ-6 demands.
- **Security testing (TQ-4) is scored against this gate.** Prompt injection via untrusted
  video metadata is an explicit requirement; an immutable, ordered proposal hash is the
  concrete mechanism that proves "untrusted metadata cannot bypass user confirmation".
- **CON-5 and CON-7 land here too.** Creation must detect "no YouTube channel" and request
  the incremental `youtube` (manage) scope only at creation time — the proposal/approval flow
  is where both behaviours must be enforced and tested.
- **Traceability (SE-5):** this note is the brain-note node for requirement FR-5.6–5.7 →
  issue → PR → tests → SK-1 → this note, so reviewers can walk the chain in Stage 4.

## Edge cases to test

- Edit one video after approval → old id rejected with `PROPOSAL_STALE`.
- Reorder only (same videos) → hash differs → rejected (order is part of approval).
- Expired proposal → rejected, user re-approves.
- Double-submit / retry after network failure → no duplicate playlist.
- Proposal built, user re-authenticates → proposal survives (user_id bound, not token bound).

## Open points

- Proposal expiry window (30 min?) — needs a decision + ADR.
- Should hash include the _constraints echo_ (topic, max length, language)? Yes — user approves constraints too.
- Where does "edit" happen — client-side only, or an explicit `update_playlist_proposal` tool? Prefer re-build (simpler, no mutable state).

## Links

- [[FR-5 Constraint Satisfaction & Duration Parsing]]
- [[SK-1 video-to-playlist Workflow]]
- [[OAuth minimum scopes and re-auth for playlist writes]]
- ADR: `docs/adr/000X-proposal-approval-binding.md` (to be written)
