# ADR-0003: Rank videos and channels using explainable metadata

- **Status:** proposed for team review
- **Date:** 2026-11-28
- **Owner:** HanishPenumarti, Team A1
- **Requirements:** FR-1.3 to FR-1.10, FR-2.2 to FR-2.5, CON-2, CON-3. Issue #4.
- **Brain evidence:** [Video ranking](../../brain/resources/similar-video-ranking.md), [engagement examples](../../brain/resources/similar-video-engagement-tiebreaker.md), [channel eligibility](../../brain/resources/similar-channel-candidate-eligibility.md).

## Context

The official API supplies candidate IDs and metadata. Two videos can share a category while discussing unrelated subjects. The learner needs to see why a result ranks highly, and the server must budget discovery calls before spending quota.

## Decision

Fit smoothed TF-IDF to the seed and eligible candidates for each request. Use Unicode word counts, IDF = 1 + log((1 + documents) / (1 + documents containing the term)), and cosine similarity. Empty text contributes zero. Score each feature on a 0-1 scale and return the three largest weighted contributions.

| Video feature | Default weight | Measurement |
| --- | ---: | --- |
| Text | 0.50 | Cosine of title, description and tags |
| Topics | 0.20 | Intersection divided by union |
| Category | 0.15 | Matching known category IDs |
| Duration | 0.10 | Shorter divided by longer known positive duration |
| Channel | 0.05 | Matching known creator IDs |

Override the five weights in that order with YTI_VIDEO_WEIGHTS, a comma-separated list of finite nonnegative numbers summing to one. Unknown metadata contributes no match. For engagement, anchor each close-score group to its highest similarity (inclusive margin 0.02). Order candidates with visible rates by (likes + comments) / views within their group. A candidate missing a count keeps its similarity-order slot. Score then ID resolves remaining ties. Anchoring prevents a chain of small gaps from reversing widely separated scores.

For channels use text 0.55, topics 0.20, modal upload category 0.15 and median upload-duration proximity 0.10. These are team design defaults. Sample up to 50 recent public uploads per profile. Combine one channel search with one video search derived from recent seed uploads and balance discovery sources within a 50-channel cap. The two searches keep discovery costs bounded.

## Alternatives and consequences

Category-only ranking loses differences within broad categories. Pure engagement ranking favors popular material even when the subject differs. Fixed-size discovery bounds the number of API calls but can miss strong results outside the candidate pool. Changing the pool can change IDF and the score of an individual result. Scores compare candidates within a request.
