from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class Organization(Base, TimestampMixin):
    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint("kind IN ('public_corpus', 'tenant')", name="ck_organization_kind"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)


class Repository(Base, TimestampMixin):
    __tablename__ = "repositories"
    __table_args__ = (
        UniqueConstraint("org_id", "id", name="uq_repository_org_id"),
        UniqueConstraint("provider", "provider_repository_id", name="uq_repository_provider_id"),
        CheckConstraint("provider = 'github'", name="ck_repository_provider"),
        CheckConstraint(
            "visibility IN ('public', 'private', 'missing')", name="ck_repository_visibility"
        ),
        CheckConstraint(
            "purge_state IN ('active', 'pending', 'purged')", name="ck_repository_purge_state"
        ),
        Index("ix_repository_org_owner_name", "org_id", "owner", "name"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(20), nullable=False, default="github")
    provider_repository_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    owner: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    clone_url: Mapped[str] = mapped_column(String(500), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(255), nullable=False)
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, default="public")
    purge_state: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    license_spdx: Mapped[str | None] = mapped_column(String(80))
    last_visibility_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Actor(Base):
    __tablename__ = "actors"
    __table_args__ = (
        PrimaryKeyConstraint("org_id", "repo_id", "id", name="pk_actor"),
        ForeignKeyConstraint(
            ["org_id", "repo_id"],
            ["repositories.org_id", "repositories.id"],
            ondelete="CASCADE",
            name="fk_actor_repository",
        ),
    )

    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    github_login: Mapped[str | None] = mapped_column(String(100))


class ActorAlias(Base):
    __tablename__ = "actor_aliases"
    __table_args__ = (
        PrimaryKeyConstraint(
            "org_id", "repo_id", "actor_id", "identity_hash", name="pk_actor_alias"
        ),
        ForeignKeyConstraint(
            ["org_id", "repo_id", "actor_id"],
            ["actors.org_id", "actors.repo_id", "actors.id"],
            ondelete="CASCADE",
            name="fk_actor_alias_actor",
        ),
    )

    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    actor_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    identity_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    encrypted_email: Mapped[str | None] = mapped_column(Text)


class Commit(Base):
    __tablename__ = "commits"
    __table_args__ = (
        PrimaryKeyConstraint("org_id", "repo_id", "oid", name="pk_commit"),
        ForeignKeyConstraint(
            ["org_id", "repo_id"],
            ["repositories.org_id", "repositories.id"],
            ondelete="CASCADE",
            name="fk_commit_repository",
        ),
        ForeignKeyConstraint(
            ["org_id", "repo_id", "author_id"],
            ["actors.org_id", "actors.repo_id", "actors.id"],
            name="fk_commit_author",
        ),
        Index("ix_commit_repo_authored", "org_id", "repo_id", "authored_at"),
    )

    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    oid: Mapped[str] = mapped_column(String(80), nullable=False)
    tree_oid: Mapped[str] = mapped_column(String(80), nullable=False)
    author_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    author_name: Mapped[str] = mapped_column(String(255), nullable=False)
    committer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    authored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    committed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_merge: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_revert: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reachable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class CommitParent(Base):
    __tablename__ = "commit_parents"
    __table_args__ = (
        PrimaryKeyConstraint("org_id", "repo_id", "child_oid", "position", name="pk_commit_parent"),
        ForeignKeyConstraint(
            ["org_id", "repo_id", "child_oid"],
            ["commits.org_id", "commits.repo_id", "commits.oid"],
            ondelete="CASCADE",
            name="fk_commit_parent_child",
        ),
        Index("ix_commit_parent_parent", "org_id", "repo_id", "parent_oid"),
    )

    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    child_oid: Mapped[str] = mapped_column(String(80), nullable=False)
    parent_oid: Mapped[str] = mapped_column(String(80), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class RepositoryRef(Base):
    __tablename__ = "refs"
    __table_args__ = (
        PrimaryKeyConstraint("org_id", "repo_id", "name", name="pk_ref"),
        ForeignKeyConstraint(
            ["org_id", "repo_id"],
            ["repositories.org_id", "repositories.id"],
            ondelete="CASCADE",
            name="fk_ref_repository",
        ),
        CheckConstraint("kind IN ('branch', 'tag', 'remote')", name="ck_ref_kind"),
    )

    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    head_oid: Mapped[str] = mapped_column(String(80), nullable=False)


class FileChange(Base):
    __tablename__ = "file_changes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["org_id", "repo_id", "commit_oid"],
            ["commits.org_id", "commits.repo_id", "commits.oid"],
            ondelete="CASCADE",
            name="fk_file_change_commit",
        ),
        Index("ix_file_change_repo_path", "org_id", "repo_id", "new_path"),
        Index("ix_file_change_commit", "org_id", "repo_id", "commit_oid"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    commit_oid: Mapped[str] = mapped_column(String(80), nullable=False)
    old_path: Mapped[str | None] = mapped_column(Text)
    new_path: Mapped[str | None] = mapped_column(Text)
    old_blob_oid: Mapped[str | None] = mapped_column(String(80))
    new_blob_oid: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(1), nullable=False)
    similarity: Mapped[int | None] = mapped_column(Integer)
    additions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deletions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class IngestionJob(Base, TimestampMixin):
    __tablename__ = "ingestion_jobs"
    __table_args__ = (
        UniqueConstraint("org_id", "id", name="uq_ingestion_job_org_id"),
        ForeignKeyConstraint(
            ["org_id", "repo_id"],
            ["repositories.org_id", "repositories.id"],
            ondelete="CASCADE",
            name="fk_ingestion_job_repository",
        ),
        CheckConstraint("state IN ('queued', 'running', 'ready', 'failed')", name="ck_job_state"),
        Index("ix_ingestion_job_repo_state", "org_id", "repo_id", "state"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    requested_head: Mapped[str] = mapped_column(String(255), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(80), nullable=False)
    state: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    commits_discovered: Mapped[int | None] = mapped_column(Integer)
    commits_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_detail: Mapped[str | None] = mapped_column(Text)


class EngineCheckpoint(Base):
    __tablename__ = "engine_checkpoints"
    __table_args__ = (
        ForeignKeyConstraint(
            ["org_id", "job_id"],
            ["ingestion_jobs.org_id", "ingestion_jobs.id"],
            ondelete="CASCADE",
            name="fk_checkpoint_job",
        ),
        UniqueConstraint("org_id", "job_id", "engine", name="uq_checkpoint_job_engine"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    engine: Mapped[str] = mapped_column(String(40), nullable=False)
    cursor: Mapped[str | None] = mapped_column(String(255))
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    engine_version: Mapped[str] = mapped_column(String(80), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class CommitOrder(Base):
    __tablename__ = "d_commit_order"
    __table_args__ = (
        PrimaryKeyConstraint("org_id", "repo_id", "commit_oid", name="pk_d_commit_order"),
        ForeignKeyConstraint(
            ["org_id", "repo_id", "commit_oid"],
            ["commits.org_id", "commits.repo_id", "commits.oid"],
            ondelete="CASCADE",
            name="fk_d_commit_order_commit",
        ),
        Index("ix_d_commit_order_topological", "org_id", "repo_id", "topological_position"),
    )

    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    commit_oid: Mapped[str] = mapped_column(String(80), nullable=False)
    topological_position: Mapped[int] = mapped_column(Integer, nullable=False)
    chronological_position: Mapped[int] = mapped_column(Integer, nullable=False)


class PurgeTombstone(Base):
    __tablename__ = "purge_tombstones"
    __table_args__ = (
        CheckConstraint(
            "reason IN ('organization_deleted', 'visibility_changed', 'legal_privacy')",
            name="ck_purge_reason",
        ),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    repo_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_identity: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
