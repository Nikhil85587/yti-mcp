"""Error types returned to the AI client.

Every error carries a machine-readable ``code`` and a human-readable ``next_step``
(NFR-5: every error states a next step).
"""

from __future__ import annotations


class YTIError(Exception):
    code = "internal_error"

    def __init__(self, message: str, next_step: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.next_step = next_step

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "next_step": self.next_step}


class InvalidInputError(YTIError):
    code = "invalid_input"


class VideoUnavailableError(YTIError):
    code = "video_unavailable"


class ChannelNotFoundError(YTIError):
    code = "channel_not_found"


class QuotaBudgetError(YTIError):
    code = "quota_budget_exceeded"


class NotImplementedYetError(YTIError):
    code = "not_implemented"
