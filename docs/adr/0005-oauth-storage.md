# ADR-0005 — Store OAuth credentials in the OS keyring

Status: proposed for review. SRS FR-6.1–5, CON-7, CON-8. Source: [Incremental OAuth scopes](../../brain/resources/incremental-oauth-scopes.md).

Use the installed desktop flow, a loopback callback and PKCE. Keep the refresh token, access token and granted scopes together in the OS keyring. Scope the credential entry to the local data directory. Public reads prefer the API key. A confirmed playlist write can request an upgrade to manage access; the operator finishes consent in the CLI.

Refresh expired access tokens and direct the user to sign in again after invalid_grant. Sign-out revokes the grant before deleting the keyring entry. An unconfirmed revocation can be retried. Purge removes local credentials and working data while preserving quota accounting.
