from datetime import UTC, datetime

import pytest

from gittime_core.pagination import CommitCursor, InvalidCommitCursor


def test_commit_cursor_round_trips() -> None:
    cursor = CommitCursor(
        committed_at=datetime(2026, 12, 2, 14, 30, 12, 123456, tzinfo=UTC),
        oid="a" * 40,
    )
    assert CommitCursor.decode(cursor.encode()) == cursor


@pytest.mark.parametrize("value", ["", "not-base64!", "e30", "a" * 513])
def test_commit_cursor_rejects_untrusted_values(value: str) -> None:
    with pytest.raises(InvalidCommitCursor):
        CommitCursor.decode(value)


def test_commit_cursor_requires_timezone_and_full_oid() -> None:
    with pytest.raises(InvalidCommitCursor, match="timezone"):
        CommitCursor(datetime(2026, 12, 2), "a" * 40)
    with pytest.raises(InvalidCommitCursor, match="identifier"):
        CommitCursor(datetime(2026, 12, 2, tzinfo=UTC), "abc1234")
