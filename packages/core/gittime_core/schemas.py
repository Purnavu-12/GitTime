from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from gittime_core.evidence import Confidence, EvidenceKind, EvidenceWeight


class ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class IntakeRequest(ApiModel):
    url: str = Field(min_length=19, max_length=500)


class IntakeResult(ApiModel):
    owner: str
    repo: str
    job_id: UUID = Field(alias="jobId")


class RepositoryIdentity(ApiModel):
    owner: str
    name: str
    default_branch: str = Field(alias="defaultBranch")
    visibility: str = "public"


class EngineProgress(ApiModel):
    engine: str = "e1_git"
    state: str
    completed: int
    discovered: int | None
    message: str | None = None


class IngestStatus(ApiModel):
    repository: RepositoryIdentity
    job_id: UUID = Field(alias="jobId")
    requested_head: str = Field(alias="requestedHead")
    commits_available: int = Field(alias="commitsAvailable")
    timeline_ready: bool = Field(alias="timelineReady")
    engine: EngineProgress
    updated_at: datetime = Field(alias="updatedAt")


class CommitRead(ApiModel):
    sha: str
    authored_at: datetime = Field(alias="authoredAt")
    committed_at: datetime = Field(alias="committedAt")
    author_name: str = Field(alias="authorName")
    author_login: str | None = Field(default=None, alias="authorLogin")
    subject: str
    parents: list[str]
    refs: list[str]
    is_merge: bool = Field(alias="isMerge")
    is_revert: bool = Field(alias="isRevert")


class CommitPage(ApiModel):
    repository: RepositoryIdentity
    commits: list[CommitRead]
    authors: list[str] = Field(default_factory=list)
    total: int
    next_cursor: str | None = Field(default=None, alias="nextCursor")
    is_complete: bool = Field(alias="isComplete")


class FileChangeRead(ApiModel):
    status: str
    old_path: str | None = Field(alias="oldPath")
    new_path: str | None = Field(alias="newPath")
    additions: int
    deletions: int
    similarity: int | None = None
    url: str


class EvidenceRefRead(ApiModel):
    id: str
    kind: EvidenceKind
    locator: str
    excerpt: str
    excerpt_hash: str = Field(alias="excerptHash")
    weight: EvidenceWeight
    url: str


class CommitDetail(ApiModel):
    repository: RepositoryIdentity
    sha: str
    authored_at: datetime = Field(alias="authoredAt")
    committed_at: datetime = Field(alias="committedAt")
    author_name: str = Field(alias="authorName")
    subject: str
    body: str
    body_truncated: bool = Field(alias="bodyTruncated")
    parents: list[str]
    refs: list[str]
    is_merge: bool = Field(alias="isMerge")
    is_revert: bool = Field(alias="isRevert")
    reachable: bool
    file_changes: list[FileChangeRead] = Field(alias="fileChanges")
    file_change_total: int = Field(alias="fileChangeTotal")
    evidence: list[EvidenceRefRead]
    evidence_confidence: Confidence = Field(alias="evidenceConfidence")
