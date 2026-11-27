"""TQ-1: ISO 8601 duration parsing (SRS §6.2.2)."""

import pytest

from yti_mcp.parsing import parse_iso8601_duration


@pytest.mark.parametrize(
    ("value", "seconds"),
    [
        ("PT1H2M10S", 3730),
        ("PT15M", 900),
        ("PT45S", 45),
        ("PT2H", 7200),
        ("P1D", 86400),
        ("P1DT1H", 90000),
        ("P1W", 604800),
        ("PT0S", 0),
        ("P0D", 0),  # an ongoing live stream
        (" PT3M ", 180),
    ],
)
def test_parses_valid_durations(value: str, seconds: int) -> None:
    assert parse_iso8601_duration(value) == seconds


@pytest.mark.parametrize(
    "value", [None, "", "P", "PT", "15:00", "PT1.5M", "garbage", "PTM", "1H", "pt5m", "PT5M5H"]
)
def test_unparseable_returns_none_not_zero(value: str | None) -> None:
    assert parse_iso8601_duration(value) is None
