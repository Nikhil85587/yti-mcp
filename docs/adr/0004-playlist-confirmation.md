# ADR-0004 — Bind approval to a stored playlist proposal

Status: proposed for teammate review. SRS §4.5, FR-5.6–9. Sources: [Write confirmation](../../brain/resources/playlist-write-confirmation.md) and [partial retries](../../brain/resources/playlist-partial-retries.md).

Store an immutable selection with a random ID and a 15-minute deadline. Display the full selection before creation. Use form elicitation when the client supports it. For clients without forms, enable client-reported approval only on a locally configured client that requires human approval for every create call. Never infer consent from metadata.

Append the approval source and proposal ID to the local audit table. Record each successful insertion before advancing. Confirmed failures can resume on the existing playlist. If the upstream outcome is unknown, stop and ask the operator to inspect YouTube before attempting another write. This trades automatic recovery from ambiguous failures for protection against duplicate playlists.
