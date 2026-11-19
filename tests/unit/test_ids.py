"""TQ-1 / TQ-4: video and channel ID extraction (FR-1.1, FR-2.1)."""

import pytest

from yti_mcp.errors import InvalidInputError
from yti_mcp.parsing.ids import extract_video_id, parse_channel_ref

VID = "aBcDeFgHiJ_"


@pytest.mark.parametrize(
    "value",
    [
        VID,
        f"https://www.youtube.com/watch?v={VID}",
        f"https://www.youtube.com/watch?v={VID}&t=42s",
        f"youtube.com/watch?v={VID}",
        f"https://m.youtube.com/watch?v={VID}",
        f"https://youtu.be/{VID}",
        f"https://youtu.be/{VID}?si=xyz",
        f"https://www.youtube.com/shorts/{VID}",
        f"https://www.youtube.com/embed/{VID}",
        f"  {VID}  ",
    ],
)
def test_extract_video_id_accepts_supported_forms(value: str) -> None:
    assert extract_video_id(value) == VID


@pytest.mark.parametrize(
    "value",
    [
        "",
        "abc",
        "aBcDeFgHiJ_x",  # 12 chars
        "https://example.com/watch?v=aBcDeFgHiJ_",
        "https://www.youtube.com/watch",
        "https://www.youtube.com/watch?v=short",
        "<script>alert(1)</script>",
        "x" * 5000,
    ],
)
def test_extract_video_id_rejects_malformed(value: str) -> None:
    with pytest.raises(InvalidInputError):
        extract_video_id(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("UC" + "a" * 22, ("id", "UC" + "a" * 22)),
        ("@someChannel", ("handle", "@someChannel")),
        ("https://www.youtube.com/@someChannel", ("handle", "@someChannel")),
        ("https://www.youtube.com/channel/UC" + "b" * 22, ("id", "UC" + "b" * 22)),
    ],
)
def test_parse_channel_ref(value: str, expected: tuple[str, str]) -> None:
    assert parse_channel_ref(value) == expected


@pytest.mark.parametrize("value", ["", "@x", "UCshort", "https://example.com/@someChannel"])
def test_parse_channel_ref_rejects_malformed(value: str) -> None:
    with pytest.raises(InvalidInputError):
        parse_channel_ref(value)
