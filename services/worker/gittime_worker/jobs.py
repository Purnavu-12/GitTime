import asyncio
import shutil
from collections.abc import Sequence
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert

from gittime_core.constants import CHECKPOINT_BATCH_SIZE, PUBLIC_ORG_ID
from gittime_core.database import IngestSessionFactory, set_request_context
from gittime_core.models import (
    Actor,
    ActorAlias,
    Commit,
    CommitOrder,
    CommitParent,
    EngineCheckpoint,
    FileChange,
    IngestionJob,
    Repository,
    RepositoryRef,
)
from gittime_core.settings import get_settings
from gittime_e1.facts import CommitFact
from gittime_e1.walk import GitWalk, open_repository

settings = get_settings()


def ingest_repository(job_id: str) -> None:
    """RQ entry point. The event loop belongs to this one worker process."""
    asyncio.run(_ingest_repository(UUID(job_id)))


async def _ingest_repository(job_id: UUID) -> None:
    scratch = settings.scratch_root / str(job_id)
    try:
        job, repository, resume_at = await _start_job(job_id)
        git_repository = open_repository(repository.clone_url, scratch)
        walk = GitWalk(
            git_repository,
            max_commits=settings.max_commits,
            head_oid=job.requested_head,
        )
        batch: list[tuple[int, CommitFact]] = []
        processed = resume_at
        await _persist_refs(job, walk)
        for position, fact in enumerate(walk.commits()):
            if position < resume_at:
                continue
            batch.append((position, fact))
            if len(batch) == CHECKPOINT_BATCH_SIZE:
                await _persist_batch(job, batch)
                processed += len(batch)
                batch.clear()
        if batch:
            await _persist_batch(job, batch)
            processed += len(batch)
        await _finish_job(job, processed)
        shutil.rmtree(scratch, ignore_errors=True)
    except Exception as error:
        await _fail_job(job_id, error)
        raise


async def _start_job(job_id: UUID) -> tuple[IngestionJob, Repository, int]:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        job = await session.get(IngestionJob, job_id)
        if job is None or job.org_id != PUBLIC_ORG_ID:
            raise LookupError("Ingestion job does not exist")
        repository = await session.scalar(
            select(Repository).where(
                Repository.org_id == job.org_id,
                Repository.id == job.repo_id,
                Repository.visibility == "public",
                Repository.purge_state == "active",
            )
        )
        if repository is None:
            raise LookupError("Repository is no longer public")
        checkpoint = await session.scalar(
            select(EngineCheckpoint).where(
                EngineCheckpoint.org_id == job.org_id,
                EngineCheckpoint.job_id == job.id,
                EngineCheckpoint.engine == "e1_git",
                EngineCheckpoint.engine_version == job.engine_version,
            )
        )
        resume_at = checkpoint.processed_count if checkpoint else 0
        if resume_at == 0:
            await session.execute(
                update(Commit)
                .where(Commit.org_id == job.org_id, Commit.repo_id == job.repo_id)
                .values(reachable=False)
            )
        job.state = "running"
        job.attempt_count += 1
        job.error_code = None
        job.error_detail = None
        await session.flush()
        session.expunge(job)
        session.expunge(repository)
        return job, repository, resume_at


async def _persist_batch(job: IngestionJob, batch: Sequence[tuple[int, CommitFact]]) -> None:
    if not batch:
        return
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        for position, fact in batch:
            await session.execute(
                insert(Actor)
                .values(
                    org_id=job.org_id,
                    repo_id=job.repo_id,
                    id=fact.author.id,
                    display_name=fact.author.display_name,
                )
                .on_conflict_do_update(
                    index_elements=[Actor.org_id, Actor.repo_id, Actor.id],
                    set_={"display_name": fact.author.display_name},
                )
            )
            await session.execute(
                insert(ActorAlias)
                .values(
                    org_id=job.org_id,
                    repo_id=job.repo_id,
                    actor_id=fact.author.id,
                    identity_hash=fact.author.identity_hash,
                )
                .on_conflict_do_nothing()
            )
            await session.execute(
                insert(Commit)
                .values(
                    org_id=job.org_id,
                    repo_id=job.repo_id,
                    oid=fact.oid,
                    tree_oid=fact.tree_oid,
                    author_id=fact.author.id,
                    author_name=fact.author.display_name,
                    committer_name=fact.committer_name,
                    authored_at=fact.authored_at,
                    committed_at=fact.committed_at,
                    subject=fact.subject,
                    body=fact.body,
                    is_merge=fact.is_merge,
                    is_revert=fact.is_revert,
                    reachable=True,
                )
                .on_conflict_do_update(
                    index_elements=[Commit.org_id, Commit.repo_id, Commit.oid],
                    set_={"reachable": True},
                )
            )
            for parent_position, parent_oid in enumerate(fact.parent_oids):
                await session.execute(
                    insert(CommitParent)
                    .values(
                        org_id=job.org_id,
                        repo_id=job.repo_id,
                        child_oid=fact.oid,
                        parent_oid=parent_oid,
                        position=parent_position,
                    )
                    .on_conflict_do_nothing()
                )
            for change_position, change in enumerate(fact.file_changes):
                change_id = uuid5(
                    NAMESPACE_URL,
                    f"gittime:file-change:{job.repo_id}:{fact.oid}:{change_position}",
                )
                await session.execute(
                    insert(FileChange)
                    .values(
                        id=change_id,
                        org_id=job.org_id,
                        repo_id=job.repo_id,
                        commit_oid=fact.oid,
                        old_path=change.old_path,
                        new_path=change.new_path,
                        old_blob_oid=change.old_blob_oid,
                        new_blob_oid=change.new_blob_oid,
                        status=change.status,
                        similarity=change.similarity,
                        additions=change.additions,
                        deletions=change.deletions,
                    )
                    .on_conflict_do_nothing(index_elements=[FileChange.id])
                )
            await session.execute(
                insert(CommitOrder)
                .values(
                    org_id=job.org_id,
                    repo_id=job.repo_id,
                    commit_oid=fact.oid,
                    topological_position=position,
                    chronological_position=position,
                )
                .on_conflict_do_update(
                    index_elements=[
                        CommitOrder.org_id,
                        CommitOrder.repo_id,
                        CommitOrder.commit_oid,
                    ],
                    set_={
                        "topological_position": position,
                        "chronological_position": position,
                    },
                )
            )

        last_position, last_fact = batch[-1]
        completed = last_position + 1
        await session.execute(
            insert(EngineCheckpoint)
            .values(
                org_id=job.org_id,
                job_id=job.id,
                engine="e1_git",
                cursor=last_fact.oid,
                processed_count=completed,
                engine_version=job.engine_version,
            )
            .on_conflict_do_update(
                constraint="uq_checkpoint_job_engine",
                set_={
                    "cursor": last_fact.oid,
                    "processed_count": completed,
                    "engine_version": job.engine_version,
                },
            )
        )
        await session.execute(
            update(IngestionJob)
            .where(IngestionJob.org_id == job.org_id, IngestionJob.id == job.id)
            .values(commits_completed=completed, state="running")
        )


async def _persist_refs(job: IngestionJob, walk: GitWalk) -> None:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        await session.execute(
            delete(RepositoryRef).where(
                RepositoryRef.org_id == job.org_id,
                RepositoryRef.repo_id == job.repo_id,
            )
        )
        for ref in walk.refs():
            await session.execute(
                insert(RepositoryRef)
                .values(
                    org_id=job.org_id,
                    repo_id=job.repo_id,
                    name=ref.name,
                    kind=ref.kind,
                    head_oid=ref.head_oid,
                )
                .on_conflict_do_update(
                    index_elements=[
                        RepositoryRef.org_id,
                        RepositoryRef.repo_id,
                        RepositoryRef.name,
                    ],
                    set_={"kind": ref.kind, "head_oid": ref.head_oid},
                )
            )


async def _finish_job(job: IngestionJob, processed: int) -> None:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        await session.execute(
            text(
                """WITH ranked AS (
                  SELECT oid, row_number() OVER (ORDER BY committed_at, oid) - 1 AS position
                  FROM commits
                  WHERE org_id = :org_id AND repo_id = :repo_id AND reachable = true
                )
                UPDATE d_commit_order AS ordering
                SET chronological_position = ranked.position
                FROM ranked
                WHERE ordering.org_id = :org_id AND ordering.repo_id = :repo_id
                  AND ordering.commit_oid = ranked.oid"""
            ),
            {"org_id": job.org_id, "repo_id": job.repo_id},
        )
        await session.execute(
            update(IngestionJob)
            .where(IngestionJob.org_id == job.org_id, IngestionJob.id == job.id)
            .values(
                state="ready",
                commits_completed=processed,
                commits_discovered=processed,
                error_code=None,
                error_detail=None,
            )
        )


async def _fail_job(job_id: UUID, error: Exception) -> None:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        await session.execute(
            update(IngestionJob)
            .where(IngestionJob.org_id == PUBLIC_ORG_ID, IngestionJob.id == job_id)
            .values(
                state="failed",
                error_code=type(error).__name__[:80],
                error_detail=str(error)[:1000],
            )
        )
