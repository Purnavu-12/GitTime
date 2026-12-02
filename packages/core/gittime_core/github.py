import re
from dataclasses import dataclass
from urllib.parse import urlparse

_GITHUB_PART = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?$")


@dataclass(frozen=True, slots=True)
class GitHubRepositoryRef:
    owner: str
    name: str

    @property
    def canonical_url(self) -> str:
        return f"https://github.com/{self.owner}/{self.name}"


class InvalidGitHubUrl(ValueError):
    pass


def parse_public_github_url(value: str) -> GitHubRepositoryRef:
    """Accept only canonical GitHub repository URLs, with no credentials or extra path."""
    parsed = urlparse(value.strip())
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port is not None
        or parsed.query
        or parsed.fragment
    ):
        raise InvalidGitHubUrl("Use https://github.com/owner/repository")

    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) != 2:
        raise InvalidGitHubUrl("The URL must point to one repository")
    owner, name = parts
    if name.endswith(".git"):
        name = name[:-4]
    if (
        not owner
        or not name
        or not _GITHUB_PART.fullmatch(owner)
        or not _GITHUB_PART.fullmatch(name)
    ):
        raise InvalidGitHubUrl("The repository owner or name is invalid")
    return GitHubRepositoryRef(owner=owner, name=name)
