"""TQ-1: chapter parsing from descriptions (FR-8.1)."""

from yti_mcp.parsing import Chapter, parse_chapters


def test_parses_standard_chapter_list() -> None:
    desc = "Intro text\n\n0:00 Intro\n2:30 Memoisation\n1:09:10 - Wrap up\n"
    assert parse_chapters(desc) == [
        Chapter(0, "Intro"),
        Chapter(150, "Memoisation"),
        Chapter(4150, "Wrap up"),
    ]


def test_accepts_bullets_and_brackets() -> None:
    desc = "- (00:00) Start\n• 01:00 | Middle\n▶ 02:00: End"
    assert [c.title for c in parse_chapters(desc)] == ["Start", "Middle", "End"]


def test_requires_first_chapter_at_zero() -> None:
    assert parse_chapters("0:30 A\n1:00 B\n2:00 C") == []


def test_requires_at_least_three() -> None:
    assert parse_chapters("0:00 A\n1:00 B") == []


def test_requires_increasing_times() -> None:
    assert parse_chapters("0:00 A\n2:00 B\n1:00 C") == []


def test_rejects_invalid_minutes() -> None:
    assert parse_chapters("0:00 A\n1:75 B\n2:00 C") == []


def test_bare_timestamp_line_is_not_a_chapter() -> None:
    """Regression: '1:23:45' alone was parsed as a chapter at 1:23 titled '45'."""
    desc = "0:00 Intro\n1:23:45\n2:00 Middle\n3:00 End"
    assert parse_chapters(desc) == [
        Chapter(0, "Intro"),
        Chapter(120, "Middle"),
        Chapter(180, "End"),
    ]


def test_title_may_start_with_a_number() -> None:
    desc = "0:00 Intro\n1:00 2 pointers\n2:00 3 sum"
    assert [c.title for c in parse_chapters(desc)] == ["Intro", "2 pointers", "3 sum"]


def test_empty_description() -> None:
    assert parse_chapters("") == []
    assert parse_chapters(None) == []
