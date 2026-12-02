# YTI-MCP system design

This document covers the Stage 2 design for the YouTube Video Intelligence MCP Server (SE-2, issue [#3](https://github.com/Nikhil85587/yti-mcp/issues/3)). It uses [SRS v0.4](srs/SRS.docx) §§2–4 and 6.2 as the baseline, and describes the implementation on `main` at [`53b7767`](https://github.com/Nikhil85587/yti-mcp/commit/53b77677a961a70c2a6e02a8eb0e8b317c961c60). The [interface contract](interfaces.md) and [tool reference](tools.md) contain the detailed public signatures and error codes.

## Component diagram

```mermaid
flowchart LR
    User[User] --> Host[MCP host and Agent Skills]
    Host <-->|JSON-RPC over stdio| Server
    subgraph App[YTI-MCP server process]
        Server[MCP SDK server] --> Tools[Tool handlers and validation]
        Tools --> Services[Discovery, library analysis, proposals and metadata]
        Server --> Approval[Playlist confirmation]
        Approval -->|Confirmed proposal| Tools
        Tools --> Quota[Quota plans and enforcement]
        Services --> Provider[YouTubeProvider interface]
        Services --> Proposals[(SQLite proposals and audit)]
        Provider --> Live[Live provider]
        Provider --> Fixture[Fixture provider]
        Live -->|Account access| Auth[OAuth credential manager]
        Live -->|Before API request| Quota
        Fixture -->|Simulated quota accounting| Quota
        Quota --> Ledger[(SQLite quota ledger)]
    end
    Live --> API[YouTube Data API v3]
    Auth --> Google[Google OAuth]
    Auth --> Keyring[OS keyring]
    Fixture --> Samples[Synthetic JSON fixtures]
```

| Component | Responsibility |
| --- | --- |
| MCP host and skills | Choose tools, display tool results, summarize metadata and present the exact playlist proposal for approval. |
| Server and tool handlers | Register the nine MCP tools over stdio, validate inputs and return a structured result with a user-facing summary or an error with a next step. The MCP layer rejects invalid argument schemas before a handler runs. |
| Services | Rank candidates (FR-1 and FR-2), recommend and summarize account activity (FR-3 and FR-4), select a constrained playlist (FR-5), and supply metadata for a client-written summary (FR-8). |
| Provider | Expose YouTube reads and playlist writes behind a common interface (SE-6). Live mode calls the official API. Fixture mode uses synthetic JSON and keeps the quota ledger and proposal state in memory. |
| Quota and OAuth | Preflight each workflow, enforce the daily share and playlist reserve at the request boundary, and obtain credentials for account calls (FR-6 and FR-7). |

See [ADR-0002](adr/0002-python-mcp-sdk-stdio-provider-interface.md), [server wiring](../src/yti_mcp/server.py), and [application context](../src/yti_mcp/app.py).

## Similarity and personal activity

For **similar videos**, the service obtains the seed and a bounded candidate set through the provider. It excludes ineligible results and ranks the remaining metadata with per-request TF-IDF cosine similarity and weighted matches for topics, category, duration, and channel. The default weights are 0.50, 0.20, 0.15, 0.10, and 0.05, respectively. Within each group anchored to its highest score and bounded by 0.02, visible engagement rates can reorder candidates. A candidate with missing engagement counts keeps its similarity-order slot. Results explain the strongest weighted matches.

For **similar channels**, the service combines at most one direct channel search and one video search derived from the seed’s recent uploads. It interleaves the discovery sources, excludes the seed and caps the candidate pool at 50 channels. An eligible profile has recent public uploads. The ranking weights are 0.55 for profile text, 0.20 for topics, 0.15 for the most common upload category, and 0.10 for median upload duration. See [ADR-0003](adr/0003-similarity-ranking.md), [video scoring](../src/yti_mcp/similarity.py), and [channel discovery and scoring](../src/yti_mcp/channel_similarity.py).

Recommendations use an authorized user’s likes, subscriptions, and playlists. Engagement analysis uses the same kinds of account activity and derives playlist-addition trends from the time the item was saved. It uses list calls for analysis. Watch history is outside the system scope. See [recommendation logic](../src/yti_mcp/recommendations.py), [engagement analysis](../src/yti_mcp/engagement.py), and SRS §§4.3–4.4.

## Sequence diagram for playlist creation

```mermaid
sequenceDiagram
    actor User
    participant Host as MCP host and skill
    participant Server as YTI-MCP server
    participant Store as Proposal store
    participant Provider as YouTube provider

    User->>Host: Provide a seed video and constraints
    Host->>Server: get_quota_status with planned calls
    Server-->>Host: Return estimate and available quota
    alt Planned workflow fits the budget
        Host->>Server: get_video_details and find_similar_videos
        Server->>Provider: Fetch seed and candidate metadata
        Provider-->>Server: Return metadata
        Server-->>Host: Return metadata summary data and ranked candidates
        Host->>Server: build_playlist_proposal
        Server->>Store: Store exact selection and 15-minute expiry
        Server-->>Host: Return proposal ID, selection and estimated write cost
        Host-->>User: Display proposal and request a decision
        alt User proceeds
            User->>Host: Confirm the reviewed selection
            Host->>Server: create_playlist with the proposal ID
            Server->>Host: Request form approval when supported
            Note over Host,Server: Otherwise the locally trusted client must require per-call approval
            alt Approval accepted, proposal active and quota available
                Server->>Store: Load proposal and prior write progress
                Server->>Provider: Check signed-in channel
                Server->>Store: Record approval source
                opt Proposal has no playlist yet
                    Server->>Store: Claim playlist creation
                    Server->>Provider: Create playlist with manage scope
                    Server->>Store: Record playlist ID on success
                end
                loop Each remaining item in order
                    Server->>Store: Claim the next item
                    Server->>Provider: Insert the item with manage scope
                    Server->>Store: Record progress on success
                end
                Server-->>Host: Return playlist URL and added items on success
            else Approval, expiry or quota check fails
                Server-->>Host: Return error and next step
            end
        else User changes constraints or cancels
            Note over Host,Server: Build a fresh proposal for changes, or stop for cancellation
        end
    else Planned workflow exceeds the budget
        Host-->>User: Explain the shortfall and stop
    end
```

A confirmed write requires a valid proposal and user-originated approval. Titles and descriptions are untrusted data. The journal records the account, playlist ID and completed item count so a definite failure can resume from the remaining items while the proposal is active. An uncertain upstream outcome leaves a pending marker and requires the user to inspect the account before another attempt. See [ADR-0004](adr/0004-playlist-confirmation.md) and [playlist persistence and write flow](../src/yti_mcp/playlist_write.py).

## Logical data model and storage

The diagram shows logical associations based on SRS §6.2.1. The SQLite implementation stores proposal selections as JSON and persists progress with the proposal record. YouTube remains the system of record for videos, channels, subscriptions, liked videos and created playlists.

```mermaid
erDiagram
    CATEGORY o|--o{ VIDEO : categorizes
    CHANNEL ||--o{ VIDEO : publishes
    CHANNEL ||--o{ SUBSCRIPTION : identifies
    VIDEO ||--o{ LIKED_VIDEO : identifies
    PLAYLIST_PROPOSAL ||--|{ PROPOSAL_ITEM : selects
    VIDEO ||--o{ PROPOSAL_ITEM : identifies
    PLAYLIST_PROPOSAL o|--o| PLAYLIST : produces
    PLAYLIST ||--o{ PLAYLIST_ITEM : contains
    VIDEO ||--o{ PLAYLIST_ITEM : identifies
    PLAYLIST_PROPOSAL ||--o{ PLAYLIST_AUDIT : records
```

| Record | Storage and lifecycle |
| --- | --- |
| Quota ledger | Live mode uses SQLite in WAL mode. The ledger records method, tool and cost against the Pacific Time quota day. A request that would overrun the share or use reserved write units for a read is rejected before reaching YouTube. |
| Proposals and approval audit | Live mode uses SQLite. Proposal lookup enforces the 15-minute expiry, and opening the proposal database removes expired proposals. Approval source and progress support audit and recovery. |
| OAuth credentials | The OS keyring stores credentials and granted scopes. The installed-app flow uses PKCE with a loopback callback. Account reads start with read-only access. A playlist write that needs additional consent tells the user how to request the manage scope through the CLI. |
| Metadata cache | The baseline includes a per-process category cache with a 24-hour refresh interval. The broader persistent metadata cache and its retention design remain open. The SRS requires a 30-day ceiling for cached metadata. |

The SRS requires local token deletion even when remote revocation fails (§4.6). The current implementation returns a retry error and retains the keyring entry when revocation cannot be confirmed. Resolve this discrepancy with the OAuth owner when reviewing [ADR-0005](adr/0005-oauth-storage.md). The SRS also lists video and channel MCP resources (§3.3). The baseline server registers tools only, so resource registration remains open. See [OAuth implementation](../src/yti_mcp/oauth.py), [quota implementation](../src/yti_mcp/quota.py), and [server registration](../src/yti_mcp/server.py).

## Verification links

| Design concern | Repository evidence |
| --- | --- |
| FR-1 and FR-2 discovery, eligibility and ranking | [Video scoring tests](../tests/unit/test_video_similarity.py), [video integration tests](../tests/integration/test_similar_videos.py), and [channel integration tests](../tests/integration/test_similar_channels.py) |
| FR-5 constraints and MCP behavior | [Playlist selection tests](../tests/unit/test_playlist_selection.py) and [MCP system tests](../tests/system/test_mcp_server.py) |
| FR-7 preflight and provider boundary | [Quota guard tests](../tests/integration/test_quota_guard.py), [quota unit tests](../tests/unit/test_quota.py), and [fixture provider tests](../tests/integration/test_fixture_provider.py) |
| SE-5 requirement-to-evidence links | [Traceability matrix](traceability.md) |
