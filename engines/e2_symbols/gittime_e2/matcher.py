from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from gittime_e2.facts import (
    AmbiguousMatch,
    ConfidenceBand,
    IdentityMatch,
    MatchEvidence,
    MatchMethod,
    MatchResult,
    SoftLink,
    SymbolObservation,
)
from gittime_e2.fingerprints import SHORT_BODY_TOKEN_FLOOR, exact_jaccard, jaro_winkler

SAME_FILE_THRESHOLD = 0.60
RENAME_NAME_THRESHOLD = 0.80
RENAME_BODY_THRESHOLD = 0.30
MOVED_EDIT_THRESHOLD = 0.75
SOFT_LINK_THRESHOLD = 0.40


@dataclass(frozen=True, slots=True)
class _Candidate:
    old: SymbolObservation
    new: SymbolObservation
    score: float
    method: MatchMethod
    confidence: ConfidenceBand
    threshold: float | None


def _evidence(candidate: _Candidate) -> MatchEvidence:
    return MatchEvidence(
        old_key=candidate.old.key,
        new_key=candidate.new.key,
        old_body_hash=candidate.old.body_hash,
        new_body_hash=candidate.new.body_hash,
        signature_equal=candidate.old.signature_hash == candidate.new.signature_hash,
        name_similarity=jaro_winkler(candidate.old.name, candidate.new.name),
        shingle_jaccard=(
            exact_jaccard(candidate.old.shingles, candidate.new.shingles)
            if candidate.old.shingles or candidate.new.shingles
            else None
        ),
        threshold=candidate.threshold,
    )


def _accept(
    candidate: _Candidate,
    matches: list[IdentityMatch],
    old_remaining: set[SymbolObservation],
    new_remaining: set[SymbolObservation],
) -> None:
    matches.append(
        IdentityMatch(
            old=candidate.old,
            new=candidate.new,
            method=candidate.method,
            confidence=candidate.confidence,
            evidence=_evidence(candidate),
        )
    )
    old_remaining.remove(candidate.old)
    new_remaining.remove(candidate.new)


def _exact_body_phase(
    old_remaining: set[SymbolObservation],
    new_remaining: set[SymbolObservation],
    matches: list[IdentityMatch],
    ambiguities: list[AmbiguousMatch],
    path_links: frozenset[tuple[str, str]],
    blocked_pairs: set[tuple[SymbolObservation, SymbolObservation]],
) -> None:
    old_qualified = {(symbol.path, symbol.qualified_name) for symbol in old_remaining}
    new_qualified = {(symbol.path, symbol.qualified_name) for symbol in new_remaining}
    old_by_hash: dict[tuple[str, str, str], list[SymbolObservation]] = defaultdict(list)
    new_by_hash: dict[tuple[str, str, str], list[SymbolObservation]] = defaultdict(list)
    for symbol in old_remaining:
        old_by_hash[(symbol.language, symbol.kind, symbol.body_hash)].append(symbol)
    for symbol in new_remaining:
        new_by_hash[(symbol.language, symbol.kind, symbol.body_hash)].append(symbol)

    for body_key in sorted(old_by_hash.keys() & new_by_hash.keys()):
        old_group = sorted(old_by_hash[body_key], key=lambda item: item.key)
        new_group = sorted(new_by_hash[body_key], key=lambda item: item.key)
        if len(old_group) != 1 or len(new_group) != 1:
            ambiguities.append(
                AmbiguousMatch(
                    phase="exact_body",
                    old_keys=tuple(item.key for item in old_group),
                    new_keys=tuple(item.key for item in new_group),
                    reason="Exact body hash is not unique on both sides",
                )
            )
            continue
        old, new = old_group[0], new_group[0]
        location_changed = old.path != new.path
        name_changed = old.qualified_name != new.qualified_name
        same_file_copy_suspected = (
            not location_changed
            and name_changed
            and (old.path, old.qualified_name) in new_qualified
            and (new.path, new.qualified_name) not in old_qualified
        )
        low_information = min(old.body_token_count, new.body_token_count) < SHORT_BODY_TOKEN_FLOOR
        lacks_cross_file_corroboration = (
            location_changed
            and (
                old.path,
                new.path,
            )
            not in path_links
        )
        incompatible_changed_identity = (
            location_changed or name_changed
        ) and old.signature_hash != new.signature_hash
        if (
            lacks_cross_file_corroboration
            or same_file_copy_suspected
            or incompatible_changed_identity
            or (
                low_information
                and not (
                    old.path == new.path
                    and old.qualified_name == new.qualified_name
                    and old.signature_hash == new.signature_hash
                )
            )
        ):
            if lacks_cross_file_corroboration:
                reason = "Cross-file continuation requires a corroborating E1 path chain"
            elif same_file_copy_suspected:
                reason = (
                    "Exact body moved to a new owner/name while the original "
                    "qualified name remains; treat as a copy until later evidence "
                    "proves a rename"
                )
            elif incompatible_changed_identity:
                reason = "Changed name/path with an incompatible signature"
            else:
                reason = (
                    "Exact body is too small to establish identity without "
                    "name/path/signature corroboration"
                )
            blocked_pairs.add((old, new))
            ambiguities.append(
                AmbiguousMatch(
                    phase="exact_body",
                    old_keys=(old.key,),
                    new_keys=(new.key,),
                    reason=reason,
                )
            )
            continue
        if old.path == new.path and old.qualified_name == new.qualified_name:
            method: MatchMethod = "exact_body"
        elif old.path == new.path:
            method = "rename_exact_body"
        elif old.qualified_name.rsplit(".", 1)[-1] == new.qualified_name.rsplit(".", 1)[-1]:
            method = "move_exact_body"
        else:
            method = "move_rename_exact_body"
        _accept(
            _Candidate(old, new, 1.0, method, "certain", None),
            matches,
            old_remaining,
            new_remaining,
        )


def _reciprocal_phase(
    *,
    phase: str,
    old_remaining: set[SymbolObservation],
    new_remaining: set[SymbolObservation],
    candidates: Iterable[_Candidate],
    matches: list[IdentityMatch],
    ambiguities: list[AmbiguousMatch],
) -> None:
    by_old: dict[SymbolObservation, list[_Candidate]] = defaultdict(list)
    by_new: dict[SymbolObservation, list[_Candidate]] = defaultdict(list)
    for candidate in candidates:
        by_old[candidate.old].append(candidate)
        by_new[candidate.new].append(candidate)

    old_best: dict[SymbolObservation, _Candidate] = {}
    new_best: dict[SymbolObservation, _Candidate] = {}
    for old, values in by_old.items():
        highest = max(value.score for value in values)
        winners = [value for value in values if value.score == highest]
        if len(winners) == 1:
            old_best[old] = winners[0]
        else:
            ambiguities.append(
                AmbiguousMatch(
                    phase=phase,
                    old_keys=(old.key,),
                    new_keys=tuple(sorted(value.new.key for value in winners)),
                    reason="Old symbol has tied best candidates",
                )
            )
    for new, values in by_new.items():
        highest = max(value.score for value in values)
        winners = [value for value in values if value.score == highest]
        if len(winners) == 1:
            new_best[new] = winners[0]
        else:
            ambiguities.append(
                AmbiguousMatch(
                    phase=phase,
                    old_keys=tuple(sorted(value.old.key for value in winners)),
                    new_keys=(new.key,),
                    reason="New symbol has tied best candidates",
                )
            )

    accepted = [
        candidate
        for old, candidate in old_best.items()
        if old in old_remaining
        and candidate.new in new_remaining
        and new_best.get(candidate.new) == candidate
    ]
    for candidate in sorted(accepted, key=lambda item: (item.old.key, item.new.key)):
        if candidate.old in old_remaining and candidate.new in new_remaining:
            _accept(candidate, matches, old_remaining, new_remaining)


def _build_candidates(
    old_remaining: set[SymbolObservation],
    new_remaining: set[SymbolObservation],
    predicate: Callable[[SymbolObservation, SymbolObservation], tuple[float, _Candidate] | None],
    blocked_pairs: set[tuple[SymbolObservation, SymbolObservation]],
) -> list[_Candidate]:
    candidates: list[_Candidate] = []
    for old in sorted(old_remaining, key=lambda item: item.key):
        for new in sorted(new_remaining, key=lambda item: item.key):
            if (old, new) in blocked_pairs:
                continue
            result = predicate(old, new)
            if result is not None:
                candidates.append(result[1])
    return candidates


def _same_name_candidate(
    old: SymbolObservation, new: SymbolObservation
) -> tuple[float, _Candidate] | None:
    if (
        old.path != new.path
        or old.language != new.language
        or old.kind != new.kind
        or old.qualified_name != new.qualified_name
        or old.signature_hash != new.signature_hash
        or min(old.body_token_count, new.body_token_count) < SHORT_BODY_TOKEN_FLOOR
    ):
        return None
    score = exact_jaccard(old.shingles, new.shingles)
    if score < SAME_FILE_THRESHOLD:
        return None
    return score, _Candidate(old, new, score, "same_name_path", "high", SAME_FILE_THRESHOLD)


def _rename_candidate(
    old: SymbolObservation, new: SymbolObservation
) -> tuple[float, _Candidate] | None:
    if (
        old.path != new.path
        or old.language != new.language
        or old.kind != new.kind
        or old.name == new.name
        or old.signature_hash != new.signature_hash
        or min(old.body_token_count, new.body_token_count) < SHORT_BODY_TOKEN_FLOOR
    ):
        return None
    name_score = jaro_winkler(old.name, new.name)
    body_score = exact_jaccard(old.shingles, new.shingles)
    if name_score < RENAME_NAME_THRESHOLD or body_score < RENAME_BODY_THRESHOLD:
        return None
    score = (name_score + body_score) / 2
    return score, _Candidate(
        old,
        new,
        score,
        "signature_name_same_file",
        "high",
        RENAME_BODY_THRESHOLD,
    )


def _moved_candidate(
    old: SymbolObservation,
    new: SymbolObservation,
    path_links: frozenset[tuple[str, str]],
) -> tuple[float, _Candidate] | None:
    if (
        old.path == new.path
        or (old.path, new.path) not in path_links
        or old.language != new.language
        or old.kind != new.kind
        or old.name != new.name
        or old.signature_hash != new.signature_hash
        or min(old.body_token_count, new.body_token_count) < SHORT_BODY_TOKEN_FLOOR
    ):
        return None
    score = exact_jaccard(old.shingles, new.shingles)
    if score < MOVED_EDIT_THRESHOLD:
        return None
    return score, _Candidate(
        old,
        new,
        score,
        "qualified_tail_moved_edit",
        "medium",
        MOVED_EDIT_THRESHOLD,
    )


def match_symbols(
    previous: Iterable[SymbolObservation],
    current: Iterable[SymbolObservation],
    *,
    path_chains: Iterable[tuple[str, str]] = (),
) -> MatchResult:
    """Match one commit transition without guessing through ambiguity."""
    path_links = frozenset(path_chains)
    old_remaining = set(previous)
    new_remaining = set(current)
    matches: list[IdentityMatch] = []
    ambiguities: list[AmbiguousMatch] = []
    blocked_pairs: set[tuple[SymbolObservation, SymbolObservation]] = set()

    _exact_body_phase(
        old_remaining,
        new_remaining,
        matches,
        ambiguities,
        path_links,
        blocked_pairs,
    )
    for phase, predicate in (
        ("same_name_path", _same_name_candidate),
        ("signature_name_same_file", _rename_candidate),
        ("qualified_tail_moved_edit", lambda old, new: _moved_candidate(old, new, path_links)),
    ):
        _reciprocal_phase(
            phase=phase,
            old_remaining=old_remaining,
            new_remaining=new_remaining,
            candidates=_build_candidates(
                old_remaining,
                new_remaining,
                predicate,
                blocked_pairs,
            ),
            matches=matches,
            ambiguities=ambiguities,
        )

    soft_links: list[SoftLink] = []
    for old in sorted(old_remaining, key=lambda item: item.key):
        if old.body_token_count < SHORT_BODY_TOKEN_FLOOR:
            continue
        scored = [
            (exact_jaccard(old.shingles, new.shingles), new)
            for new in new_remaining
            if new.body_token_count >= SHORT_BODY_TOKEN_FLOOR
            and new.language == old.language
            and new.kind == old.kind
        ]
        if not scored:
            continue
        highest = max(score for score, _ in scored)
        winners = [new for score, new in scored if score == highest]
        if highest >= SOFT_LINK_THRESHOLD and len(winners) == 1:
            soft_links.append(SoftLink(old=old, new=winners[0], similarity=highest))

    return MatchResult(
        matches=tuple(sorted(matches, key=lambda item: (item.old.key, item.new.key))),
        births=tuple(sorted(new_remaining, key=lambda item: item.key)),
        deaths=tuple(sorted(old_remaining, key=lambda item: item.key)),
        soft_links=tuple(soft_links),
        ambiguities=tuple(ambiguities),
    )
