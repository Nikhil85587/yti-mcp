"""TQ-1 / TQ-4 / SEC-3: video and channel ID extraction (FR-1.1, FR-2.1)."""

import pytest

from yti_mcp.errors import InvalidInputError
from yti_mcp.parsing import ChannelRef, extract_video_id, parse_channel_ref

VID = "aBcDeFgHiJ_"
UC = "UC" + "a" * 22


@pytest.mark.parametrize(
    "value",
    [
        VID,
        f"  {VID}  ",
        f"https://www.youtube.com/watch?v={VID}",
        f"https://www.youtube.com/watch?v={VID}&t=42s&list=PL123",
        f"youtube.com/watch?v={VID}",
        f"https://m.youtube.com/watch?v={VID}",
        f"https://music.youtube.com/watch?v={VID}",
        f"https://youtu.be/{VID}",
        f"https://youtu.be/{VID}?si=xyz",
        f"https://www.youtube.com/shorts/{VID}",
        f"https://www.youtube.com/embed/{VID}",
        f"https://www.youtube.com/live/{VID}",
    ],
)
def test_extract_video_id_accepts_supported_forms(value: str) -> None:
    assert extract_video_id(value) == VID


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        "abc",
        "aBcDeFgHiJ_x",  # 12 characters
        "aBcDeFgHiJ!",  # illegal character
        "https://example.com/watch?v=aBcDeFgHiJ_",
        "https://www.youtube.com/watch",
        "https://www.youtube.com/watch?v=short",
        "https://www.youtube.com/channel/" + UC,
        "<script>alert(1)</script>",
        "'; DROP TABLE quota_ledger; --",
        "x" * 5000,
    ],
)
def test_extract_video_id_rejects_malformed(value: str) -> None:
    with pytest.raises(InvalidInputError) as err:
        extract_video_id(value)
    assert err.value.details["parameter"] == "video"


def test_error_message_does_not_echo_huge_input() -> None:
    with pytest.raises(InvalidInputError) as err:
        extract_video_id("y" * 1000 + "!")
    assert len(err.value.message) < 200


@pytest.mark.parametrize("value", [None, 123, ["x"]])
def test_extract_video_id_rejects_non_strings(value: object) -> None:
    with pytest.raises(InvalidInputError):
        extract_video_id(value)  # type: ignore[arg-type]


def test_nocookie_embed_is_accepted() -> None:
    assert extract_video_id(f"https://www.youtube-nocookie.com/embed/{VID}") == VID


@pytest.mark.parametrize(
    "value",
    [
        f"https://www.youtube.com/watch?v={VID}%0A",  # decoded to a trailing newline
        f"https://www.youtube.com/watch?v={VID}%0D%0A",
        f"https://www.youtube.com/shorts/{VID}%0A",
    ],
)
def test_encoded_newline_is_never_accepted(value: str) -> None:
    """Regression: `re.match(...$)` accepted 'ID\\n' and passed it on to the API."""
    with pytest.raises(InvalidInputError):
        extract_video_id(value)


def test_encoded_newline_in_channel_url_is_rejected() -> None:
    with pytest.raises(InvalidInputError):
        parse_channel_ref(f"https://www.youtube.com/channel/{UC}%0A")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("@चैनल_नाम", ChannelRef("handle", "@चैनल_नाम")),  # non-Latin handles are valid
        (
            "https://www.youtube.com/@%E0%A4%9A%E0%A5%88%E0%A4%A8%E0%A4%B2",
            ChannelRef("handle", "@चैनल"),
        ),
        ("@some.channel-name_1", ChannelRef("handle", "@some.channel-name_1")),
    ],
)
def test_handles_in_any_script(value: str, expected: ChannelRef) -> None:
    assert parse_channel_ref(value) == expected


@pytest.mark.parametrize(
    "value", ["@has space", "@a/b/c", "@what?x=1", "@" + "x" * 31, "@ab", "@bad\nname"]
)
def test_malformed_handles_rejected(value: str) -> None:
    with pytest.raises(InvalidInputError):
        parse_channel_ref(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (UC, ChannelRef("id", UC)),
        ("@someChannel", ChannelRef("handle", "@someChannel")),
        ("https://www.youtube.com/@someChannel", ChannelRef("handle", "@someChannel")),
        ("https://www.youtube.com/@someChannel/videos", ChannelRef("handle", "@someChannel")),
        ("youtube.com/channel/" + UC, ChannelRef("id", UC)),
    ],
)
def test_parse_channel_ref(value: str, expected: ChannelRef) -> None:
    assert parse_channel_ref(value) == expected


@pytest.mark.parametrize(
    "value", ["", "@x", "UCshort", "someChannel", "https://example.com/@someChannel"]
)
def test_parse_channel_ref_rejects_malformed(value: str) -> None:
    with pytest.raises(InvalidInputError):
        parse_channel_ref(value)
