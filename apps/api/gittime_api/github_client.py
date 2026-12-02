from dataclasses import dataclass
from urllib.parse import quote

import httpx

from gittime_core.github import GitHubRepositoryRef
from gittime_core.settings import get_settings


class RepositoryNotPublic(LookupError):
    pass


class GitHubUnavailable(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class GitHubMetadata:
    provider_repository_id: int
    owner: str
    name: str
    clone_url: str
    default_branch: str
    requested_head: str
    license_spdx: str | None


async def fetch_public_metadata(reference: GitHubRepositoryRef) -> GitHubMetadata:
    settings = get_settings()
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GitTime/0.1",
    }
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    url = f"https://api.github.com/repos/{reference.owner}/{reference.name}"
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            response = await client.get(url, headers=headers)
    except httpx.HTTPError as error:
        raise GitHubUnavailable("GitHub could not be reached") from error

    if response.status_code == 404:
        raise RepositoryNotPublic("Repository not found or not public")
    if response.status_code == 403:
        raise GitHubUnavailable("GitHub rate limit reached; configure GITHUB_TOKEN")
    if response.status_code != 200:
        raise GitHubUnavailable(f"GitHub returned {response.status_code}")

    payload = response.json()
    if payload.get("private") or payload.get("visibility") != "public":
        raise RepositoryNotPublic("Only public repositories are supported")
    owner = payload["owner"]["login"]
    name = payload["name"]
    branch = payload["default_branch"]
    commit_url = f"https://api.github.com/repos/{owner}/{name}/commits/{quote(branch, safe='')}"
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            head_response = await client.get(commit_url, headers=headers)
    except httpx.HTTPError as error:
        raise GitHubUnavailable("GitHub could not resolve the default branch head") from error
    if head_response.status_code != 200:
        raise GitHubUnavailable(
            f"GitHub could not resolve the default branch head ({head_response.status_code})"
        )
    requested_head = head_response.json().get("sha")
    if not isinstance(requested_head, str) or len(requested_head) < 40:
        raise GitHubUnavailable("GitHub returned an invalid default branch head")
    return GitHubMetadata(
        provider_repository_id=int(payload["id"]),
        owner=owner,
        name=name,
        clone_url=payload["clone_url"],
        default_branch=branch,
        requested_head=requested_head,
        license_spdx=(payload.get("license") or {}).get("spdx_id"),
    )
