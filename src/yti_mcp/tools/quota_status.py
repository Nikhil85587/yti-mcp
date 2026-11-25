"""FR-7.5: ``get_quota_status``: used, remaining and reserved units, and estimates."""

from __future__ import annotations

from yti_mcp.app import AppContext
from yti_mcp.errors import InvalidInputError
from yti_mcp.models import PlannedCall, ToolResult
from yti_mcp.quota import planned_methods
from yti_mcp.tools.common import tool_handler

NAME = "get_quota_status"
MAX_PLANNED_CALLS = 50


@tool_handler(NAME)
def get_quota_status(ctx: AppContext, planned_calls: list[PlannedCall] | None = None) -> ToolResult:
    if planned_calls and len(planned_calls) > MAX_PLANNED_CALLS:
        raise InvalidInputError(
            f"planned_calls may list at most {MAX_PLANNED_CALLS} calls.",
            details={"parameter": "planned_calls"},
        )
    methods = planned_methods(planned_calls) if planned_calls else []  # validates tool names

    status = ctx.quota.status()
    data: dict[str, object] = {"quota": status}
    summary = (
        f"{status['used']} of {status['daily_share']} units used today; "
        f"{status['remaining']} remain ({status['reserved_for_playlists']} reserved for playlists)."
    )
    if status["exhausted_at_google"]:
        summary += " YouTube has reported the project's quota as used up until the reset."

    if planned_calls:
        # Same rule as the pre-flight check, so this answer always matches what the
        # tools will do: reads must fit outside the reserve, reads + writes in the rest.
        check = ctx.quota.evaluate(methods)
        fits = check.fits and not status["exhausted_at_google"]
        data["plan"] = {
            "estimated_units": check.needed,
            "read_units": check.read_units,
            "write_units": check.write_units,
            "available_units": check.available,
            "fits": fits,
        }
        verdict = "fits" if fits else "does NOT fit"
        summary += f" The planned workflow needs up to {check.needed} units and {verdict}."

    return ToolResult(data=data, summary=summary)
