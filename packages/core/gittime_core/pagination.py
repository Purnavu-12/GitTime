"""Opaque, validated cursors for stable commit pagination."""

from __future__ import annotations

import base64
import binascii
import json
import re
from dataclasses import dataclass
from datetime import datetime

_CURSOR_VERSION = 1
_COMMIT_OID = re.compile(r"^[0-9a-f]{40}$")


class InvalidCommitCursor(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class CommitCursor:
    committed_at: datetime
    oid: str

    def __post_init__(self) -> None:
        if self.committed_at.tzinfo is None:
            raise InvalidCommitCursor("cursor timestamp must include a timezone")
        if _COMMIT_OID.fullmatch(self.oid) is None:
            raise InvalidCommitCursor("cursor commit identifier is invalid")

    def encode(self) -> str:
        payload = json.dumps(
            {
                "v": _CURSOR_VERSION,
                "t": self.committed_at.isoformat(),
                "o": self.oid,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode()
        return base64.urlsafe_b64encode(payload).decode().rstrip("=")

    @classmethod
    def decode(cls, value: str) -> CommitCursor:
        if not value or len(value) > 512:
            raise InvalidCommitCursor("commit cursor is invalid")
        try:
            padding = "=" * (-len(value) % 4)
            payload = json.loads(base64.b64decode(value + padding, altchars=b"-_", validate=True))
            if not isinstance(payload, dict) or set(payload) != {"o", "t", "v"}:
                raise InvalidCommitCursor("commit cursor has an unknown shape")
            if payload["v"] != _CURSOR_VERSION:
                raise InvalidCommitCursor("commit cursor version is unsupported")
            timestamp = datetime.fromisoformat(payload["t"])
            oid = payload["o"]
            if not isinstance(oid, str):
                raise InvalidCommitCursor("commit cursor identifier is invalid")
            return cls(committed_at=timestamp, oid=oid)
        except (binascii.Error, json.JSONDecodeError, TypeError, ValueError) as error:
            if isinstance(error, InvalidCommitCursor):
                raise
            raise InvalidCommitCursor("commit cursor is invalid") from error
