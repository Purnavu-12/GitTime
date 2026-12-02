from __future__ import annotations

from uuid import UUID

import pytest
from pydantic import ValidationError

from gittime_core.evidence import (
    CitationValidation,
    CrossRepositoryEvidence,
    EvidenceBoundary,
    EvidenceRef,
    EvidenceSource,
    Rationale,
    SubjectRef,
    assert_evidence_boundary,
    build_excerpt,
    cap_confidence,
    commit_message_evidence,
    derive_confidence,
    evidence_hash,
    normalise_excerpt,
    validate_citations,
)

SHA = "a" * 40
OTHER_SHA = "b" * 40


def _ref(
    evidence_id: str = "e1",
    *,
    kind: str = "commit",
    locator: str = SHA,
    text: str = "Add audience scoping",
    weight: str = "direct",
    url: str | None = None,
) -> EvidenceRef:
    excerpt, digest = build_excerpt(text)
    return EvidenceRef(
        id=evidence_id,
        kind=kind,  # type: ignore[arg-type]
        locator=locator,
        excerpt=excerpt,
        excerpt_hash=digest,
        weight=weight,  # type: ignore[arg-type]
        url=url or f"https://github.com/octo/hello/commit/{locator if kind == 'commit' else SHA}",
    )


def _rationale(claim: str, evidence: list[EvidenceRef], confidence: str = "high") -> Rationale:
    return Rationale(
        subject=SubjectRef(kind="commit", locator=SHA),
        claim_md=claim,
        could_not_find=["No linked pull request was ingested."],
        evidence=evidence,
        confidence=confidence,  # type: ignore[arg-type]
        evidence_hash=evidence_hash(evidence),
        prompt_version="quote-commit/1",
        model="none",
    )


def test_excerpt_normalisation_is_stable_under_unicode_whitespace() -> None:
    spaced = normalise_excerpt("Add\u00a0audience   scoping")
    assert spaced == "Add audience scoping"
    excerpt, digest = build_excerpt("Add\u00a0audience   scoping")
    again, again_digest = build_excerpt("Add audience scoping")
    assert excerpt == again == "Add audience scoping"
    assert digest == again_digest
    assert len(digest) == 64


def test_excerpt_truncates_on_a_word_boundary_within_280_characters() -> None:
    excerpt, digest = build_excerpt("word " * 200)
    assert len(excerpt) <= 280
    assert excerpt.endswith("...")
    assert "  " not in excerpt
    EvidenceRef(
        id="e1",
        kind="commit",
        locator=SHA,
        excerpt=excerpt,
        excerpt_hash=digest,
        weight="direct",
        url=f"https://github.com/octo/hello/commit/{SHA}",
    )


def test_excerpt_hash_must_match_the_stored_text() -> None:
    excerpt, digest = build_excerpt("Add audience scoping")
    with pytest.raises(ValidationError, match="excerpt_hash"):
        EvidenceRef(
            id="e1",
            kind="commit",
            locator=SHA,
            excerpt=excerpt,
            excerpt_hash="0" * 64,
            weight="direct",
            url=f"https://github.com/octo/hello/commit/{SHA}",
        )
    assert digest != "0" * 64


def test_commit_locator_rejects_a_short_sha() -> None:
    excerpt, digest = build_excerpt("Add audience scoping")
    with pytest.raises(ValidationError, match="40-character"):
        EvidenceRef(
            id="e1",
            kind="commit",
            locator="abc1234",
            excerpt=excerpt,
            excerpt_hash=digest,
            weight="direct",
            url="https://github.com/octo/hello/commit/abc1234",
        )


def test_diff_hunk_doc_and_metric_locators() -> None:
    hunk = f"{SHA}:{OTHER_SHA}:src/auth.ts@12,4"
    doc = f"{OTHER_SHA}:docs/adr/0001.md#L3-L9"
    metric = "co_change(a,b)=lift@math/cochange-coupling.md#derivation"
    for kind, locator, text in (
        ("diff_hunk", hunk, "token audience check"),
        ("doc", doc, "Record the audience decision"),
        ("metric", metric, "co-change lift"),
    ):
        excerpt, digest = build_excerpt(text)
        EvidenceRef(
            id="e2",
            kind=kind,  # type: ignore[arg-type]
            locator=locator,
            excerpt=excerpt,
            excerpt_hash=digest,
            weight="corroborating",
            url=f"https://github.com/octo/hello/commit/{SHA}",
        )
    excerpt, digest = build_excerpt("bad")
    with pytest.raises(ValidationError):
        EvidenceRef(
            id="e2",
            kind="diff_hunk",
            locator=f"{SHA}:../secrets@1,1",
            excerpt=excerpt,
            excerpt_hash=digest,
            weight="corroborating",
            url=f"https://github.com/octo/hello/commit/{SHA}",
        )


def test_evidence_hash_ignores_order_ids_and_urls() -> None:
    first = _ref("e1", text="alpha message")
    second = _ref("e2", text="beta message", weight="corroborating")
    swapped_ids = [
        first.model_copy(update={"id": "e9", "url": "https://github.com/octo/hello/commit/" + SHA}),
        second.model_copy(update={"id": "e8", "url": "https://github.com/octo/hello"}),
    ]
    assert evidence_hash([first, second]) == evidence_hash([second, first])
    assert evidence_hash([first, second]) == evidence_hash(swapped_ids)


def test_confidence_ladder_and_cap() -> None:
    direct = _ref(weight="direct")
    corroborating = [
        _ref("e1", text="one source", weight="corroborating"),
        _ref("e2", text="another source", weight="corroborating"),
    ]
    circumstantial = _ref(weight="circumstantial")
    assert derive_confidence([direct]) == "high"
    assert derive_confidence(corroborating) == "medium"
    assert derive_confidence([circumstantial]) == "low"
    assert derive_confidence([direct], verification_failed=True) == "low"
    assert derive_confidence([direct], degraded=True) == "low"
    assert cap_confidence("high", "medium") == "medium"
    assert cap_confidence("low", "high") == "low"
    assert cap_confidence("medium", None) == "medium"


def test_uncited_sentence_is_dropped_and_a_fabricated_id_cannot_survive() -> None:
    evidence = [_ref()]
    result = validate_citations(
        "The commit message states the audience change. [^e1] A later sentence invents a reason. "
        "Another sentence cites [^e9].",
        evidence,
    )
    assert isinstance(result, CitationValidation)
    assert result.kept == ("The commit message states the audience change. [^e1]",)
    assert result.unknown_ids == ("e9",)
    assert result.rejected is True

    kept = validate_citations(
        "The commit message states the audience change. [^e1] "
        "The diff is described elsewhere. "
        "No third claim is made here. [^e1]",
        evidence,
    )
    assert kept.rejected is False
    assert len(kept.dropped) == 1
    assert kept.unused_ids == ()


def test_more_than_four_markers_drops_the_sentence() -> None:
    evidence = [_ref(f"e{index}", text=f"source {index}") for index in range(1, 6)]
    claim = "Too many markers [^e1] [^e2] [^e3] [^e4] [^e5]."
    result = validate_citations(claim, evidence)
    assert result.kept == ()
    assert result.dropped == (claim,)


def test_rationale_rejects_raised_confidence_and_unused_evidence() -> None:
    evidence = [_ref(weight="circumstantial")]
    with pytest.raises(ValidationError, match="confidence cannot exceed"):
        _rationale("The timing lines up with the rollout. [^e1]", evidence, confidence="high")
    stored = _rationale(
        "The timing lines up with the rollout. [^e1]",
        evidence,
        confidence="low",
    )
    assert stored.confidence == "low"

    extra = [_ref("e1"), _ref("e2", text="unused source")]
    with pytest.raises(ValidationError, match="citation rules"):
        _rationale("Only the first source is used. [^e1]", extra, confidence="high")


def test_commit_message_evidence_stays_inside_the_repository() -> None:
    ref = commit_message_evidence(
        sha=SHA,
        subject="Define the public ingestion contract",
        body="Anonymous reads stay on the public corpus.\n\nNo key is required.",
        owner="octo",
        name="hello",
    )
    assert ref.kind == "commit"
    assert ref.locator == SHA
    assert ref.weight == "direct"
    assert ref.excerpt.startswith("Define the public ingestion contract")
    assert len(ref.excerpt) <= 280
    boundary = EvidenceBoundary(
        org_id=UUID("00000000-0000-0000-0000-000000000000"),
        repository_id=UUID("11111111-1111-1111-1111-111111111111"),
        visibility="public",
    )
    assert_evidence_boundary(
        [ref],
        [EvidenceSource(evidence_id=ref.id, boundary=boundary)],
        expected=boundary,
        owner="octo",
        name="hello",
    )
    with pytest.raises(ValidationError):
        commit_message_evidence(
            sha="abc",
            subject="short",
            body="",
            owner="octo",
            name="hello",
        )


def test_cross_repository_and_visibility_boundaries_are_rejected() -> None:
    expected = EvidenceBoundary(
        org_id=UUID("00000000-0000-0000-0000-000000000000"),
        repository_id=UUID("11111111-1111-1111-1111-111111111111"),
        visibility="public",
    )
    foreign_repo = expected.model_copy(
        update={"repository_id": UUID("22222222-2222-2222-2222-222222222222")}
    )
    private_source = expected.model_copy(update={"visibility": "private"})
    ref = _ref()
    for boundary in (foreign_repo, private_source):
        with pytest.raises(CrossRepositoryEvidence, match="crosses"):
            assert_evidence_boundary(
                [ref],
                [EvidenceSource(evidence_id=ref.id, boundary=boundary)],
                expected=expected,
                owner="octo",
                name="hello",
            )

    foreign_url = _ref(url="https://github.com/other/repo/commit/" + SHA)
    with pytest.raises(CrossRepositoryEvidence, match="does not resolve inside"):
        assert_evidence_boundary(
            [foreign_url],
            [EvidenceSource(evidence_id=foreign_url.id, boundary=expected)],
            expected=expected,
            owner="octo",
            name="hello",
        )
