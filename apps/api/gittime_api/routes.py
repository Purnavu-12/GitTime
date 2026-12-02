import re
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, status
from redis import Redis
from rq import Queue
from sqlalchemy import and_, func, or_, select, text, update

from gittime_api.github_client import (
    GitHubUnavailable,
    RepositoryNotPublic,
    fetch_public_metadata,
)
from gittime_core.constants import (
    COMMIT_BODY_LIMIT,
    COMMIT_FILE_CHANGE_LIMIT,
    DEFAULT_ENGINE_VERSION,
    PUBLIC_ORG_ID,
)
from gittime_core.database import SessionFactory, anonymous_session, set_request_context
from gittime_core.evidence import (
    EvidenceBoundary,
    EvidenceSource,
    assert_evidence_boundary,
    commit_message_evidence,
    derive_confidence,
)
from gittime_core.github import InvalidGitHubUrl, github_file_change_url, parse_public_github_url
from gittime_core.models import (
    Commit,
    CommitParent,
    FileChange,
    IngestionJob,
    Repository,
    RepositoryRef,
)
from gittime_core.pagination import CommitCursor, InvalidCommitCursor
from gittime_core.schemas import (
    CommitDetail,
    CommitPage,
    CommitRead,
    EngineProgress,
    EvidenceRefRead,
    FileChangeRead,
    IngestStatus,
    IntakeRequest,
    IntakeResult,
    RepositoryIdentity,
)
from gittime_core.settings import get_settings

router = APIRouter(prefix="/v1")
settings = get_settings()


def _identity(repository: Repository) -> RepositoryIdentity:
    return RepositoryIdentity(
        owner=repository.owner,
        name=repository.name,
        default_branch=repository.default_branch,
    )


@router.post(
    "/repositories/intake",
    response_model=IntakeResult,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["repositories"],
)
async def intake_repository(request: IntakeRequest) -> IntakeResult:
    try:
        reference = parse_public_github_url(request.url)
        metadata = await fetch_public_metadata(reference)
    except InvalidGitHubUrl as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except RepositoryNotPublic as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except GitHubUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    should_enqueue = False
    async with SessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        await session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"), {"key": metadata.provider_repository_id}
        )
        repository = await session.scalar(
            select(Repository).where(
                Repository.provider == "github",
                Repository.provider_repository_id == metadata.provider_repository_id,
            )
        )
        if repository is None:
            repository = Repository(
                org_id=PUBLIC_ORG_ID,
                provider="github",
                provider_repository_id=metadata.provider_repository_id,
                owner=metadata.owner,
                name=metadata.name,
                clone_url=metadata.clone_url,
                default_branch=metadata.default_branch,
                visibility="public",
                purge_state="active",
                license_spdx=metadata.license_spdx,
                last_visibility_check_at=datetime.now(UTC),
            )
            session.add(repository)
            await session.flush()
        else:
            repository.owner = metadata.owner
            repository.name = metadata.name
            repository.clone_url = metadata.clone_url
            repository.default_branch = metadata.default_branch
            repository.visibility = "public"
            repository.purge_state = "active"
            repository.license_spdx = metadata.license_spdx
            repository.last_visibility_check_at = datetime.now(UTC)

        job = await session.scalar(
            select(IngestionJob)
            .where(
                IngestionJob.org_id == PUBLIC_ORG_ID,
                IngestionJob.repo_id == repository.id,
                IngestionJob.requested_head == metadata.requested_head,
                IngestionJob.engine_version == DEFAULT_ENGINE_VERSION,
            )
            .order_by(IngestionJob.created_at.desc())
            .limit(1)
        )
        if job is None:
            job = IngestionJob(
                org_id=PUBLIC_ORG_ID,
                repo_id=repository.id,
                requested_head=metadata.requested_head,
                engine_version=DEFAULT_ENGINE_VERSION,
                state="queued",
            )
            session.add(job)
            await session.flush()
            should_enqueue = True
        elif job.state == "failed":
            job.state = "queued"
            job.error_code = None
            job.error_detail = None
            should_enqueue = True
        job_id = job.id

    if should_enqueue:
        try:
            queue = Queue("gittime-ingest", connection=Redis.from_url(settings.redis_url))
            queue.enqueue(
                "gittime_worker.jobs.ingest_repository",
                str(job_id),
                result_ttl=86_400,
                failure_ttl=604_800,
            )
        except Exception as error:
            async with SessionFactory() as session, session.begin():
                await set_request_context(session, org_id=None, is_anonymous=True)
                await session.execute(
                    update(IngestionJob)
                    .where(
                        IngestionJob.org_id == PUBLIC_ORG_ID,
                        IngestionJob.id == job_id,
                    )
                    .values(
                        state="failed",
                        error_code="queue_unavailable",
                        error_detail="The ingestion queue was unavailable at enqueue time.",
                    )
                )
            raise HTTPException(
                status_code=503,
                detail="Repository accepted, but the ingestion queue is unavailable",
            ) from error

    return IntakeResult(owner=metadata.owner, repo=metadata.name, job_id=job_id)


async def _public_repository(owner: str, name: str) -> Repository:
    async for session in anonymous_session():
        repository = await session.scalar(
            select(Repository).where(
                func.lower(Repository.owner) == owner.casefold(),
                func.lower(Repository.name) == name.casefold(),
                Repository.org_id == PUBLIC_ORG_ID,
                Repository.visibility == "public",
                Repository.purge_state == "active",
            )
        )
        if repository is None:
            raise HTTPException(status_code=404, detail="Public repository not found")
        # Returning here closes the session generator early, which rolls the transaction back and
        # expires every attached instance. Detach first so callers can still read its columns.
        session.expunge(repository)
        return repository
    raise RuntimeError("Session dependency did not yield")


@router.get(
    "/repositories/{owner}/{name}/ingest", response_model=IngestStatus, tags=["repositories"]
)
async def ingest_status(owner: str, name: str) -> IngestStatus:
    repository = await _public_repository(owner, name)
    async for session in anonymous_session():
        job = await session.scalar(
            select(IngestionJob)
            .where(IngestionJob.org_id == PUBLIC_ORG_ID, IngestionJob.repo_id == repository.id)
            .order_by(IngestionJob.created_at.desc())
            .limit(1)
        )
        if job is None:
            raise HTTPException(status_code=404, detail="No ingestion exists for this repository")
        return IngestStatus(
            repository=_identity(repository),
            job_id=job.id,
            requested_head=job.requested_head,
            commits_available=job.commits_completed,
            timeline_ready=job.commits_completed > 0,
            engine=EngineProgress(
                state=job.state,
                completed=job.commits_completed,
                discovered=job.commits_discovered,
                message=(
                    "The latest durable batch is available." if job.commits_completed else None
                ),
            ),
            updated_at=job.updated_at,
        )
    raise RuntimeError("Session dependency did not yield")


@router.get("/repositories/{owner}/{name}/commits", response_model=CommitPage, tags=["history"])
async def list_commits(
    owner: str,
    name: str,
    limit: int = Query(default=100, ge=1, le=500),
    cursor: str = Query(default="", max_length=512),
    q: str = Query(default="", max_length=200),
    author: str = Query(default="", max_length=255),
) -> CommitPage:
    repository = await _public_repository(owner, name)
    try:
        decoded_cursor = CommitCursor.decode(cursor) if cursor else None
    except InvalidCommitCursor as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    async for session in anonymous_session():
        base_conditions = (
            Commit.org_id == PUBLIC_ORG_ID,
            Commit.repo_id == repository.id,
            Commit.reachable.is_(True),
        )
        filtered_conditions = list(base_conditions)
        if q:
            escaped_q = q.replace("%", "\\%").replace("_", "\\_")
            filtered_conditions.append(
                or_(
                    Commit.subject.ilike(f"%{escaped_q}%", escape="\\"),
                    Commit.oid.ilike(f"{escaped_q}%", escape="\\"),
                )
            )
        if author:
            filtered_conditions.append(Commit.author_name == author)
        if decoded_cursor is not None:
            filtered_conditions.append(
                or_(
                    Commit.committed_at < decoded_cursor.committed_at,
                    and_(
                        Commit.committed_at == decoded_cursor.committed_at,
                        Commit.oid > decoded_cursor.oid,
                    ),
                )
            )
        total_conditions = [condition for condition in filtered_conditions]
        if decoded_cursor is not None:
            total_conditions.pop()
        total = await session.scalar(
            select(func.count()).select_from(Commit).where(*total_conditions)
        )
        authors = list(
            (
                await session.scalars(
                    select(Commit.author_name)
                    .where(*base_conditions)
                    .distinct()
                    .order_by(Commit.author_name)
                )
            ).all()
        )
        rows_with_sentinel = (
            await session.scalars(
                select(Commit)
                .where(*filtered_conditions)
                .order_by(Commit.committed_at.desc(), Commit.oid)
                .limit(limit + 1)
            )
        ).all()
        has_more = len(rows_with_sentinel) > limit
        rows = rows_with_sentinel[:limit]
        next_cursor = (
            CommitCursor(committed_at=rows[-1].committed_at, oid=rows[-1].oid).encode()
            if has_more and rows
            else None
        )
        oids = [row.oid for row in rows]
        parents: dict[str, list[str]] = {oid: [] for oid in oids}
        refs: dict[str, list[str]] = {oid: [] for oid in oids}
        if oids:
            for child, parent in await session.execute(
                select(CommitParent.child_oid, CommitParent.parent_oid)
                .where(
                    CommitParent.org_id == PUBLIC_ORG_ID,
                    CommitParent.repo_id == repository.id,
                    CommitParent.child_oid.in_(oids),
                )
                .order_by(CommitParent.child_oid, CommitParent.position)
            ):
                parents[child].append(parent)
            for ref_name, head in await session.execute(
                select(RepositoryRef.name, RepositoryRef.head_oid).where(
                    RepositoryRef.org_id == PUBLIC_ORG_ID,
                    RepositoryRef.repo_id == repository.id,
                    RepositoryRef.head_oid.in_(oids),
                )
            ):
                refs[head].append(ref_name)
        latest_job = await session.scalar(
            select(IngestionJob)
            .where(IngestionJob.org_id == PUBLIC_ORG_ID, IngestionJob.repo_id == repository.id)
            .order_by(IngestionJob.created_at.desc())
            .limit(1)
        )
        commits = [
            CommitRead(
                sha=row.oid,
                authored_at=row.authored_at,
                committed_at=row.committed_at,
                author_name=row.author_name,
                subject=row.subject,
                parents=parents[row.oid],
                refs=refs[row.oid],
                is_merge=row.is_merge,
                is_revert=row.is_revert,
            )
            for row in rows
        ]
        return CommitPage(
            repository=_identity(repository),
            commits=commits,
            authors=authors,
            total=total or 0,
            next_cursor=next_cursor,
            is_complete=latest_job is not None and latest_job.state == "ready",
        )
    raise RuntimeError("Session dependency did not yield")


_COMMIT_OID = re.compile(r"^[0-9a-f]{7,40}$")


def _file_change_read(
    change: FileChange,
    *,
    owner: str,
    name: str,
    sha: str,
    parent_sha: str | None,
) -> FileChangeRead:
    return FileChangeRead(
        status=change.status,
        old_path=change.old_path,
        new_path=change.new_path,
        additions=change.additions,
        deletions=change.deletions,
        similarity=change.similarity,
        url=github_file_change_url(
            owner=owner,
            name=name,
            sha=sha,
            new_path=change.new_path,
            old_path=change.old_path,
            parent_sha=parent_sha,
        ),
    )


@router.get(
    "/repositories/{owner}/{name}/commits/{sha}",
    response_model=CommitDetail,
    tags=["history"],
)
async def read_commit(owner: str, name: str, sha: str) -> CommitDetail:
    """Return one durable commit, its diff summary, and a quotation of its message.

    The evidence id cites that quotation. This endpoint does not generate a rationale.
    """
    needle = sha.casefold()
    if _COMMIT_OID.fullmatch(needle) is None:
        raise HTTPException(status_code=422, detail="Commit identifier must be hexadecimal")
    repository = await _public_repository(owner, name)
    async for session in anonymous_session():
        rows = (
            await session.scalars(
                select(Commit)
                .where(
                    Commit.org_id == PUBLIC_ORG_ID,
                    Commit.repo_id == repository.id,
                    Commit.oid.startswith(needle),
                )
                .order_by(Commit.oid)
                .limit(2)
            )
        ).all()
        if not rows:
            raise HTTPException(status_code=404, detail="Commit is not in the durable record")
        exact = next((item for item in rows if item.oid == needle), None)
        if exact is None and len(rows) > 1:
            raise HTTPException(
                status_code=409,
                detail="Commit prefix matches more than one durable commit",
            )
        row = exact or rows[0]
        parents = [
            parent
            for (parent,) in await session.execute(
                select(CommitParent.parent_oid)
                .where(
                    CommitParent.org_id == PUBLIC_ORG_ID,
                    CommitParent.repo_id == repository.id,
                    CommitParent.child_oid == row.oid,
                )
                .order_by(CommitParent.position)
            )
        ]
        ref_names = [
            ref_name
            for (ref_name,) in await session.execute(
                select(RepositoryRef.name)
                .where(
                    RepositoryRef.org_id == PUBLIC_ORG_ID,
                    RepositoryRef.repo_id == repository.id,
                    RepositoryRef.head_oid == row.oid,
                )
                .order_by(RepositoryRef.name)
            )
        ]
        file_change_total = await session.scalar(
            select(func.count())
            .select_from(FileChange)
            .where(
                FileChange.org_id == PUBLIC_ORG_ID,
                FileChange.repo_id == repository.id,
                FileChange.commit_oid == row.oid,
            )
        )
        changes = (
            await session.scalars(
                select(FileChange)
                .where(
                    FileChange.org_id == PUBLIC_ORG_ID,
                    FileChange.repo_id == repository.id,
                    FileChange.commit_oid == row.oid,
                )
                .order_by(
                    FileChange.new_path.asc().nulls_last(),
                    FileChange.old_path.asc().nulls_last(),
                    FileChange.id,
                )
                .limit(COMMIT_FILE_CHANGE_LIMIT)
            )
        ).all()
        parent_sha = parents[0] if parents else None
        evidence = commit_message_evidence(
            sha=row.oid,
            subject=row.subject,
            body=row.body,
            owner=repository.owner,
            name=repository.name,
        )
        boundary = EvidenceBoundary(
            org_id=repository.org_id,
            repository_id=repository.id,
            visibility="public",
        )
        assert_evidence_boundary(
            [evidence],
            [EvidenceSource(evidence_id=evidence.id, boundary=boundary)],
            expected=boundary,
            owner=repository.owner,
            name=repository.name,
        )
        body = row.body
        body_truncated = len(body) > COMMIT_BODY_LIMIT
        if body_truncated:
            body = body[:COMMIT_BODY_LIMIT]
        return CommitDetail(
            repository=_identity(repository),
            sha=row.oid,
            authored_at=row.authored_at,
            committed_at=row.committed_at,
            author_name=row.author_name,
            subject=row.subject,
            body=body,
            body_truncated=body_truncated,
            parents=parents,
            refs=ref_names,
            is_merge=row.is_merge,
            is_revert=row.is_revert,
            reachable=row.reachable,
            file_changes=[
                _file_change_read(
                    change,
                    owner=repository.owner,
                    name=repository.name,
                    sha=row.oid,
                    parent_sha=parent_sha,
                )
                for change in changes
            ],
            file_change_total=file_change_total or 0,
            evidence=[
                EvidenceRefRead(
                    id=evidence.id,
                    kind=evidence.kind,
                    locator=evidence.locator,
                    excerpt=evidence.excerpt,
                    excerpt_hash=evidence.excerpt_hash,
                    weight=evidence.weight,
                    url=evidence.url,
                )
            ],
            evidence_confidence=derive_confidence([evidence]),
        )
    raise RuntimeError("Session dependency did not yield")
