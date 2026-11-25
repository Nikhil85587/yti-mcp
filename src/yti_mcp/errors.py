"""Common error contract for every tool (NFR-5, TQ-4).

Every failure a tool reports is a ``YTIError`` with a stable machine-readable ``code``,
a human-readable ``message`` and a ``next_step`` that tells the user what to do.
Tools never leak raw exceptions, tokens or HTTP bodies to the client.

The codes are part of the frozen interface (docs/interfaces.md). Add new codes there
first, then here.
"""

from __future__ import annotations

from typing import Any


class YTIError(Exception):
    """Base class. Subclasses set ``code`` and a default ``next_step``."""

    code = "internal_error"
    default_next_step = "Try again. If it keeps failing, report it with the steps you took."

    def __init__(
        self,
        message: str,
        next_step: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.next_step = next_step or self.default_next_step
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "next_step": self.next_step,
        }
        if self.details:
            out["details"] = self.details
        return out


# --- Input -------------------------------------------------------------------------


class InvalidInputError(YTIError):
    """A parameter failed validation. Raised before any API call (no quota spent)."""

    code = "invalid_input"
    default_next_step = "Fix the highlighted parameter and try again."


# --- Resources ---------------------------------------------------------------------


class VideoUnavailableError(YTIError):
    """The video is private, deleted, or otherwise not returned by the API (FR-1, FR-8)."""

    code = "video_unavailable"
    default_next_step = "Check the link, or try a different video."


class ChannelNotFoundError(YTIError):
    """No channel matches the given URL, handle or ID (FR-2)."""

    code = "channel_not_found"
    default_next_step = "Check the channel URL, @handle or ID."


class ChannelUnavailableError(YTIError):
    """The channel exists but is terminated or has no public content (FR-2)."""

    code = "channel_unavailable"
    default_next_step = "Try a different channel."


class NotFoundError(YTIError):
    """Any other resource (playlist, proposal) that does not exist."""

    code = "not_found"
    default_next_step = "Check the ID and try again."


# --- Quota (FR-7) ------------------------------------------------------------------


class QuotaBudgetError(YTIError):
    """Our own pre-flight check rejected the workflow before any API call (FR-7.3, TQ-6)."""

    code = "quota_budget_exceeded"
    default_next_step = "Wait for the daily reset at midnight Pacific Time, or narrow the request."


class QuotaExceededError(YTIError):
    """Google rejected a request with ``quotaExceeded``. Never retried (TQ-4)."""

    code = "quota_exceeded"
    default_next_step = (
        "The project's daily YouTube quota is used up. Try again after midnight Pacific Time."
    )


class RateLimitedError(YTIError):
    """Rate limited (``rateLimitExceeded`` / HTTP 429) even after retries with backoff."""

    code = "rate_limited"
    default_next_step = "Wait a minute and try again."


# --- Auth (FR-6) -------------------------------------------------------------------


class AuthRequiredError(YTIError):
    """The tool needs the user to sign in, or to grant an extra scope (FR-6.2)."""

    code = "auth_required"
    default_next_step = "Run `yti auth login` in a terminal, then try again."


class ReauthRequiredError(YTIError):
    """The refresh token expired or was revoked (``invalid_grant``, CON-4, FR-6.3)."""

    code = "reauth_required"
    default_next_step = "Your sign-in expired. Run `yti auth login` again, then retry."


class ChannelRequiredError(YTIError):
    """The Google account has no YouTube channel (``youtubeSignupRequired``, CON-5)."""

    code = "youtube_channel_required"
    default_next_step = (
        "Creating playlists needs a YouTube channel. Create one at youtube.com "
        "(profile menu, then 'Create a channel') and try again."
    )


# --- Upstream / internal -----------------------------------------------------------


class UpstreamError(YTIError):
    """YouTube returned an unexpected error, timed out, or could not be reached."""

    code = "upstream_error"
    default_next_step = "YouTube did not respond as expected. Try again in a moment."


class NotImplementedYetError(YTIError):
    """The tool is part of the frozen interface but its feature has not landed yet."""

    code = "not_implemented"
    default_next_step = "This feature is still being built."
