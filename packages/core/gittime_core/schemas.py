from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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


class CommitPage(ApiModel):
    repository: RepositoryIdentity
    commits: list[CommitRead]
    authors: list[str] = Field(default_factory=list)
    total: int
    is_complete: bool = Field(alias="isComplete")
