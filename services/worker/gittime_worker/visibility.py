import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select

from gittime_core.constants import PUBLIC_ORG_ID
from gittime_core.database import IngestSessionFactory, set_request_context
from gittime_core.models import PurgeTombstone, Repository
from gittime_core.settings import get_settings

settings = get_settings()


def sweep_public_visibility() -> None:
    """RQ entry point for the daily public-to-private lifecycle sweep."""
    asyncio.run(_sweep_public_visibility())


async def _sweep_public_visibility() -> None:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        repositories = (
            await session.scalars(
                select(Repository).where(
                    Repository.org_id == PUBLIC_ORG_ID,
                    Repository.visibility == "public",
                    Repository.purge_state == "active",
                )
            )
        ).all()

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GitTime/0.1",
    }
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
        for repository in repositories:
            response = await client.get(
                f"https://api.github.com/repositories/{repository.provider_repository_id}"
            )
            if response.status_code == 403:
                raise RuntimeError("GitHub rate limit reached during visibility sweep")
            if response.status_code == 404:
                await _purge_repository(repository, "missing")
                continue
            if response.status_code != 200:
                continue
            payload = response.json()
            if payload.get("private") or payload.get("visibility") != "public":
                await _purge_repository(repository, "private")
            else:
                await _refresh_repository(repository.id, payload)


async def _refresh_repository(repo_id: UUID, payload: dict[str, object]) -> None:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        repository = await session.get(Repository, repo_id)
        if repository is None:
            return
        owner = payload.get("owner")
        if isinstance(owner, dict):
            owner_login = owner.get("login")
            if isinstance(owner_login, str):
                repository.owner = owner_login
        name = payload.get("name")
        clone_url = payload.get("clone_url")
        default_branch = payload.get("default_branch")
        if isinstance(name, str):
            repository.name = name
        if isinstance(clone_url, str):
            repository.clone_url = clone_url
        if isinstance(default_branch, str):
            repository.default_branch = default_branch
        repository.last_visibility_check_at = datetime.now(UTC)


async def _purge_repository(repository: Repository, observed_visibility: str) -> None:
    async with IngestSessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        current = await session.scalar(
            select(Repository).where(
                Repository.org_id == repository.org_id,
                Repository.id == repository.id,
            )
        )
        if current is None:
            return
        session.add(
            PurgeTombstone(
                id=uuid4(),
                org_id=current.org_id,
                repo_id=current.id,
                reason="visibility_changed",
                provider_identity={
                    "provider": current.provider,
                    "provider_repository_id": current.provider_repository_id,
                    "last_owner": current.owner,
                    "last_name": current.name,
                    "observed_visibility": observed_visibility,
                },
            )
        )
        await session.delete(current)
