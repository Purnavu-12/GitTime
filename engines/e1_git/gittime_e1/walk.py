import hashlib
import tempfile
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

import pygit2

from gittime_e1.errors import CommitLimitExceeded, RepositoryUnavailable
from gittime_e1.facts import ActorFact, CommitFact, FileChangeFact, RefFact, WalkSummary

_REVERT_PREFIXES = ("revert ", "back out ", "backout ")


def _signature_time(signature: pygit2.Signature) -> datetime:
    zone = timezone(timedelta(minutes=signature.offset))
    return datetime.fromtimestamp(signature.time, tz=zone)


def _actor(signature: pygit2.Signature) -> ActorFact:
    name = (signature.name or "Unknown").strip() or "Unknown"
    email = (signature.email or "").strip().casefold()
    identity = f"{name.casefold()}\0{email}"
    identity_hash = hashlib.sha256(identity.encode()).hexdigest()
    return ActorFact(
        id=uuid5(NAMESPACE_URL, f"gittime:actor:{identity_hash}"),
        display_name=name,
        identity_hash=identity_hash,
    )


def _status(delta: pygit2.DiffDelta) -> str:
    value = delta.status_char()
    return value if value in {"A", "D", "M", "R", "C", "T", "U"} else "M"


def _oid(value: object) -> str | None:
    rendered = str(value)
    return None if rendered == "0000000000000000000000000000000000000000" else rendered


def open_repository(source: str | Path, scratch_root: Path | None = None) -> pygit2.Repository:
    source_text = str(source)
    candidate = Path(source_text)
    try:
        if candidate.exists():
            return pygit2.Repository(str(candidate.resolve()))
        root = scratch_root or Path(tempfile.mkdtemp(prefix="gittime-e1-"))
        root.mkdir(parents=True, exist_ok=True)
        destination = root / "repo.git"
        if destination.exists():
            return pygit2.Repository(str(destination))
        return pygit2.clone_repository(source_text, str(destination), bare=True)
    except (OSError, pygit2.GitError) as error:
        raise RepositoryUnavailable(f"Could not open repository: {error}") from error


class GitWalk:
    def __init__(
        self,
        repository: pygit2.Repository,
        *,
        max_commits: int = 100_000,
        head_oid: str | None = None,
    ) -> None:
        self.repository = repository
        self.max_commits = max_commits
        head_object = repository.revparse_single(head_oid or "HEAD")
        self.head: pygit2.Commit = (
            head_object
            if isinstance(head_object, pygit2.Commit)
            else head_object.peel(pygit2.Commit)
        )

    def refs(self) -> tuple[RefFact, ...]:
        facts: list[RefFact] = []
        for name in self.repository.references:
            try:
                reference = self.repository.references[name].resolve()
                target = reference.target
                if not isinstance(target, pygit2.Oid):
                    continue
                target_object = self.repository.get(target)
                if target_object is None:
                    continue
                commit = (
                    target_object
                    if isinstance(target_object, pygit2.Commit)
                    else target_object.peel(pygit2.Commit)
                )
                kind = (
                    "branch"
                    if name.startswith("refs/heads/")
                    else "tag"
                    if name.startswith("refs/tags/")
                    else "remote"
                )
                facts.append(RefFact(name=name, kind=kind, head_oid=str(commit.id)))
            except (KeyError, pygit2.GitError):
                continue
        return tuple(sorted(facts, key=lambda item: item.name))

    def commits(self) -> Iterator[CommitFact]:
        sort_mode = pygit2.enums.SortMode.TOPOLOGICAL | pygit2.enums.SortMode.TIME
        for position, commit in enumerate(self.repository.walk(self.head.id, sort_mode), start=1):
            if position > self.max_commits:
                raise CommitLimitExceeded(
                    f"Repository exceeds the configured {self.max_commits:,}-commit limit"
                )
            yield self._commit_fact(commit)

    def summary(self) -> WalkSummary:
        refs = self.refs()
        actors: set[UUID] = set()
        commit_count = 0
        file_change_count = 0
        for commit in self.commits():
            commit_count += 1
            actors.add(commit.author.id)
            file_change_count += len(commit.file_changes)
        return WalkSummary(
            head_oid=str(self.head.id),
            commit_count=commit_count,
            ref_count=len(refs),
            actor_count=len(actors),
            file_change_count=file_change_count,
        )

    def _commit_fact(self, commit: pygit2.Commit) -> CommitFact:
        message = commit.message or ""
        subject, _, body = message.partition("\n")
        return CommitFact(
            oid=str(commit.id),
            tree_oid=str(commit.tree_id),
            parent_oids=tuple(str(parent.id) for parent in commit.parents),
            author=_actor(commit.author),
            committer_name=(commit.committer.name or "Unknown").strip() or "Unknown",
            authored_at=_signature_time(commit.author),
            committed_at=_signature_time(commit.committer),
            subject=subject.strip() or "(no subject)",
            body=body.strip(),
            is_merge=len(commit.parents) > 1,
            is_revert=subject.casefold().startswith(_REVERT_PREFIXES),
            file_changes=self._file_changes(commit),
        )

    def _file_changes(self, commit: pygit2.Commit) -> tuple[FileChangeFact, ...]:
        diff = (
            commit.parents[0].tree.diff_to_tree(commit.tree)
            if commit.parents
            else commit.tree.diff_to_tree(swap=True)
        )
        diff.find_similar(
            flags=pygit2.enums.DiffFind.FIND_RENAMES | pygit2.enums.DiffFind.FIND_COPIES
        )
        changes: list[FileChangeFact] = []
        for patch in diff:
            if patch is None:
                continue
            delta = patch.delta
            changes.append(
                FileChangeFact(
                    old_path=delta.old_file.path or None,
                    new_path=delta.new_file.path or None,
                    old_blob_oid=_oid(delta.old_file.id),
                    new_blob_oid=_oid(delta.new_file.id),
                    status=_status(delta),
                    similarity=delta.similarity or None,
                    additions=patch.line_stats[1],
                    deletions=patch.line_stats[2],
                )
            )
        return tuple(changes)
