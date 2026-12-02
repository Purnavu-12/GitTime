"""Evidence citation format from design-notes/0008.

Retrieval assigns opaque ``eN`` ids. A stored claim may cite only those ids, so a
fabricated commit SHA cannot appear as a citation. Confidence is derived from the
evidence weights; a caller may lower it and cannot raise it.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Literal, Self
from urllib.parse import quote, urlparse
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from gittime_core.github import github_commit_url

EvidenceKind = Literal[
    "commit",
    "diff_hunk",
    "pr",
    "pr_comment",
    "issue",
    "issue_comment",
    "doc",
    "symbol",
    "release",
    "metric",
]
EvidenceWeight = Literal["direct", "corroborating", "circumstantial"]
Confidence = Literal["high", "medium", "low"]

EXCERPT_LIMIT = 280
MAX_MARKERS_PER_SENTENCE = 4
_DROPPED_RATIO_LIMIT = 1 / 3
_CONFIDENCE_RANK: dict[Confidence, int] = {"low": 0, "medium": 1, "high": 2}
_MARKER = re.compile(r"\[\^(e[1-9]\d*)\]")
_SENTENCE_BOUNDARY = re.compile(r"(?:(?<=[.!?])\s+(?!\[\^)|(?<=\])\s+(?=[A-Z0-9]))")
_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_POSITIVE_INT = re.compile(r"[1-9]\d*")
_EVIDENCE_ID = re.compile(r"^e[1-9]\d*$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class EvidenceError(ValueError):
    """A citation failed a structural rule."""


class CrossRepositoryEvidence(EvidenceError):
    """An evidence URL leaves the repository the claim describes."""


def normalise_excerpt(text: str) -> str:
    """NFKC-normalise and collapse whitespace, including non-breaking spaces."""
    return " ".join(unicodedata.normalize("NFKC", text).split())


def hash_excerpt(excerpt: str) -> str:
    """Hash the stored excerpt. The excerpt must already be normalised."""
    return hashlib.sha256(excerpt.encode()).hexdigest()


def build_excerpt(text: str, *, limit: int = EXCERPT_LIMIT) -> tuple[str, str]:
    """Return a normalised excerpt of at most ``limit`` characters and its hash."""
    if limit < 4:
        raise EvidenceError("excerpt limit must leave room for an ellipsis")
    normalised = normalise_excerpt(text)
    if not normalised:
        raise EvidenceError("excerpt source is empty")
    if len(normalised) <= limit:
        excerpt = normalised
    else:
        clipped = normalised[: limit - 3].rstrip()
        space = clipped.rfind(" ")
        if space >= limit // 2:
            clipped = clipped[:space].rstrip()
        if not clipped:
            clipped = normalised[: limit - 3]
        excerpt = f"{clipped}..."
    if len(excerpt) > limit:
        raise EvidenceError("excerpt truncation exceeded the limit")
    return excerpt, hash_excerpt(excerpt)


def derive_confidence(
    evidence: list[EvidenceRef] | tuple[EvidenceRef, ...],
    *,
    verification_failed: bool = False,
    degraded: bool = False,
) -> Confidence:
    """Confidence is a function of the evidence set, never a model self-report."""
    if verification_failed or degraded or not evidence:
        return "low"
    direct = sum(ref.weight == "direct" for ref in evidence)
    corroborating = sum(ref.weight == "corroborating" for ref in evidence)
    if direct >= 1:
        return "high"
    if corroborating >= 2:
        return "medium"
    return "low"


def cap_confidence(derived: Confidence, proposed: Confidence | None) -> Confidence:
    """A caller may lower derived confidence. A higher proposal is ignored."""
    if proposed is None or _CONFIDENCE_RANK[proposed] > _CONFIDENCE_RANK[derived]:
        return derived
    return proposed


def evidence_hash(evidence: list[EvidenceRef] | tuple[EvidenceRef, ...]) -> str:
    """Order-independent hash. Ids and permalinks are deliberately excluded."""
    parts = sorted(f"{ref.kind}|{ref.locator}|{ref.excerpt_hash}" for ref in evidence)
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def evidence_url_in_repository(url: str, owner: str, name: str) -> bool:
    prefix = f"https://github.com/{quote(owner, safe='')}/{quote(name, safe='')}/"
    repository = prefix[:-1]
    return url == repository or url.startswith(prefix)


class EvidenceBoundary(BaseModel):
    """Provenance assigned by retrieval, never inferred from a permalink."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    org_id: UUID
    repository_id: UUID
    visibility: Literal["public", "private"]


class EvidenceSource(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_id: str
    boundary: EvidenceBoundary

    @field_validator("evidence_id")
    @classmethod
    def source_id(cls, value: str) -> str:
        if not _EVIDENCE_ID.fullmatch(value):
            raise ValueError("evidence source id must be an eN token")
        return value


def assert_evidence_boundary(
    evidence: list[EvidenceRef] | tuple[EvidenceRef, ...],
    sources: list[EvidenceSource] | tuple[EvidenceSource, ...],
    *,
    expected: EvidenceBoundary,
    owner: str,
    name: str,
) -> None:
    """Prove each ref came from the subject repository and visibility boundary."""
    by_id = {source.evidence_id: source.boundary for source in sources}
    if len(by_id) != len(sources):
        raise CrossRepositoryEvidence("evidence source ids must be unique")
    for ref in evidence:
        if by_id.get(ref.id) != expected:
            raise CrossRepositoryEvidence(
                f"{ref.id} crosses the subject repository or visibility boundary"
            )
        if not evidence_url_in_repository(ref.url, owner, name):
            raise CrossRepositoryEvidence(f"{ref.id} does not resolve inside {owner}/{name}")


class CitationValidation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kept: tuple[str, ...]
    dropped: tuple[str, ...]
    unknown_ids: tuple[str, ...]
    unused_ids: tuple[str, ...]
    rejected: bool

    @property
    def kept_md(self) -> str:
        return " ".join(self.kept)


def validate_citations(
    claim_md: str,
    evidence: list[EvidenceRef] | tuple[EvidenceRef, ...],
) -> CitationValidation:
    """Drop uncited or over-cited sentences instead of failing the whole claim.

    The claim is rejected when more than one third of its sentences are dropped,
    or when it contains no sentence at all.
    """
    known = {ref.id for ref in evidence}
    sentences = [
        part.strip() for part in _SENTENCE_BOUNDARY.split(claim_md.strip()) if part.strip()
    ]
    kept: list[str] = []
    dropped: list[str] = []
    unknown: list[str] = []
    used: set[str] = set()
    for sentence in sentences:
        markers = _MARKER.findall(sentence)
        stranger = [marker for marker in markers if marker not in known]
        unknown.extend(stranger)
        if not markers or len(markers) > MAX_MARKERS_PER_SENTENCE or stranger:
            dropped.append(sentence)
            continue
        kept.append(sentence)
        used.update(markers)
    unused = tuple(ref.id for ref in evidence if ref.id not in used)
    ratio = len(dropped) / len(sentences) if sentences else 1
    rejected = not sentences or ratio > _DROPPED_RATIO_LIMIT
    return CitationValidation(
        kept=tuple(kept),
        dropped=tuple(dropped),
        unknown_ids=tuple(dict.fromkeys(unknown)),
        unused_ids=unused,
        rejected=rejected,
    )


class EvidenceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    kind: EvidenceKind
    locator: str
    excerpt: str = Field(min_length=1, max_length=EXCERPT_LIMIT)
    excerpt_hash: str
    weight: EvidenceWeight
    url: str = Field(min_length=12, max_length=2000)

    @field_validator("id")
    @classmethod
    def evidence_id(cls, value: str) -> str:
        if not _EVIDENCE_ID.fullmatch(value):
            raise ValueError("evidence id must be a retrieval-assigned eN token")
        return value

    @field_validator("excerpt")
    @classmethod
    def normalised_excerpt(cls, value: str) -> str:
        if value != normalise_excerpt(value):
            raise ValueError("excerpt must be NFKC-normalised and whitespace-collapsed")
        return value

    @field_validator("excerpt_hash")
    @classmethod
    def digest_shape(cls, value: str) -> str:
        if not _SHA256.fullmatch(value):
            raise ValueError("excerpt_hash must be a sha256 hex digest")
        return value

    @field_validator("url")
    @classmethod
    def https_permalink(cls, value: str) -> str:
        parsed = urlparse(value)
        if (
            parsed.scheme != "https"
            or parsed.hostname is None
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("evidence url must be https and must not carry credentials")
        return value

    @model_validator(mode="after")
    def integrity(self) -> Self:
        if self.excerpt_hash != hash_excerpt(self.excerpt):
            raise ValueError("excerpt_hash does not match the excerpt")
        _validate_locator(self.kind, self.locator)
        return self


class SubjectRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["commit", "symbol", "repository"]
    locator: str = Field(min_length=1, max_length=500)


class Rationale(BaseModel):
    """A stored explanation. Construct this only after ``validate_citations``."""

    model_config = ConfigDict(extra="forbid")

    format_version: int = 1
    subject: SubjectRef
    claim_md: str = Field(min_length=1, max_length=8000)
    could_not_find: list[str] = Field(default_factory=list, max_length=20)
    evidence: list[EvidenceRef] = Field(min_length=1, max_length=24)
    confidence: Confidence
    evidence_hash: str
    prompt_version: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=80)
    generation_degraded: bool = False

    @field_validator("could_not_find")
    @classmethod
    def gaps_are_text(cls, value: list[str]) -> list[str]:
        for item in value:
            if not item.strip() or len(item) > 500:
                raise ValueError(
                    "could_not_find entries must be non-empty and at most 500 characters"
                )
        return value

    @field_validator("evidence_hash")
    @classmethod
    def evidence_digest_shape(cls, value: str) -> str:
        if not _SHA256.fullmatch(value):
            raise ValueError("evidence_hash must be a sha256 hex digest")
        return value

    @model_validator(mode="after")
    def citation_contract(self) -> Self:
        if self.format_version != 1:
            raise ValueError("unsupported rationale format_version")
        ids = [ref.id for ref in self.evidence]
        if len(ids) != len(set(ids)):
            raise ValueError("evidence ids must be unique")
        checked = validate_citations(self.claim_md, self.evidence)
        if checked.rejected or checked.dropped or checked.unknown_ids or checked.unused_ids:
            raise ValueError("claim does not satisfy the citation rules")
        if self.evidence_hash != evidence_hash(self.evidence):
            raise ValueError("evidence_hash does not match the evidence set")
        derived = derive_confidence(self.evidence, degraded=self.generation_degraded)
        if _CONFIDENCE_RANK[self.confidence] > _CONFIDENCE_RANK[derived]:
            raise ValueError("confidence cannot exceed the evidence-derived value")
        return self


def commit_message_evidence(
    *,
    sha: str,
    subject: str,
    body: str,
    owner: str,
    name: str,
    evidence_id: str = "e1",
) -> EvidenceRef:
    """Quote a commit message. The weight is direct because the claim is the quotation."""
    full_sha = sha.casefold()
    message = "\n\n".join(part.strip() for part in (subject, body) if part and part.strip())
    excerpt, digest = build_excerpt(message or "(no subject)")
    return EvidenceRef(
        id=evidence_id,
        kind="commit",
        locator=full_sha,
        excerpt=excerpt,
        excerpt_hash=digest,
        weight="direct",
        url=github_commit_url(owner, name, full_sha),
    )


def _validate_locator(kind: EvidenceKind, locator: str) -> None:
    if kind == "commit":
        _require(_SHA40.fullmatch(locator), "commit locator must be a full 40-character SHA")
        return
    if kind == "diff_hunk":
        _validate_diff_hunk(locator)
        return
    if kind in {"pr", "issue"}:
        _require(_POSITIVE_INT.fullmatch(locator), f"{kind} locator must be a positive integer")
        return
    if kind in {"pr_comment", "issue_comment"}:
        _validate_comment(locator)
        return
    if kind == "doc":
        _validate_doc(locator)
        return
    if kind == "symbol":
        _validate_symbol(locator)
        return
    if kind == "release":
        _require(
            re.fullmatch(r"[^\s@]{1,200}", locator) is not None,
            "release locator must be a tag without whitespace",
        )
        return
    if kind == "metric":
        _require(
            re.fullmatch(r"\S+@math/[a-z0-9-]+\.md#[a-z0-9-]+", locator) is not None,
            "metric locator must cite a math derivation anchor",
        )
        return
    raise EvidenceError(f"unsupported evidence kind: {kind}")


def _validate_diff_hunk(locator: str) -> None:
    left, separator, right = locator.rpartition("@")
    if not separator or not re.fullmatch(r"\d+,\d+", right):
        raise EvidenceError("diff_hunk locator must end with @start,lines")
    sha, blob, path = _split_address(left)
    _require_path(path)
    _require(
        _SHA40.fullmatch(sha) and _SHA40.fullmatch(blob), "diff_hunk SHAs must be 40 characters"
    )


def _validate_doc(locator: str) -> None:
    if "#" not in locator:
        raise EvidenceError("doc locator must include a line range")
    address, _, lines = locator.rpartition("#")
    if not re.fullmatch(r"L\d+-L\d+", lines):
        raise EvidenceError("doc locator line range must look like #La-Lb")
    blob, _, path = address.partition(":")
    _require_path(path)
    _require(_SHA40.fullmatch(blob) is not None, "doc locator must lead with a blob SHA")


def _validate_comment(locator: str) -> None:
    base, separator, extra = locator.partition(":")
    matched = re.fullmatch(r"([1-9]\d*)#c([1-9]\d*)", base)
    if matched is None:
        raise EvidenceError("comment locator must look like 512#c91")
    if not separator:
        return
    path, line_separator, line = extra.rpartition(":")
    if not line_separator or not line.isdigit() or not path:
        raise EvidenceError("review comment path must look like path:line")
    _require_path(path)


def _validate_symbol(locator: str) -> None:
    symbol_id, separator, sha = locator.rpartition("@")
    if not separator or not symbol_id or any(char.isspace() for char in symbol_id):
        raise EvidenceError("symbol locator must look like symbol-id@commit-sha")
    _require(_SHA40.fullmatch(sha) is not None, "symbol locator commit SHA must be 40 characters")


def _split_address(value: str) -> tuple[str, str, str]:
    parts = value.split(":", 2)
    if len(parts) != 3 or any(part == "" for part in parts):
        raise EvidenceError("locator must contain sha, blob, and path")
    return parts[0], parts[1], parts[2]


def _require_path(path: str) -> None:
    pieces = path.split("/")
    if (
        not path
        or path.startswith("/")
        or "\\" in path
        or any(piece in {"", ".", ".."} for piece in pieces)
    ):
        raise EvidenceError("locator path must be a relative repository path")


def _require(condition: object, message: str) -> None:
    if not condition:
        raise EvidenceError(message)
