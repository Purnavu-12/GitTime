from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ActorFact:
    id: UUID
    display_name: str
    identity_hash: str


@dataclass(frozen=True, slots=True)
class FileChangeFact:
    old_path: str | None
    new_path: str | None
    old_blob_oid: str | None
    new_blob_oid: str | None
    status: str
    similarity: int | None
    additions: int
    deletions: int


@dataclass(frozen=True, slots=True)
class CommitFact:
    oid: str
    tree_oid: str
    parent_oids: tuple[str, ...]
    author: ActorFact
    committer_name: str
    authored_at: datetime
    committed_at: datetime
    subject: str
    body: str
    is_merge: bool
    is_revert: bool
    file_changes: tuple[FileChangeFact, ...]


@dataclass(frozen=True, slots=True)
class RefFact:
    name: str
    kind: str
    head_oid: str


@dataclass(frozen=True, slots=True)
class WalkSummary:
    head_oid: str
    commit_count: int
    ref_count: int
    actor_count: int
    file_change_count: int
