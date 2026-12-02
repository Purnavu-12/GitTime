from dataclasses import dataclass
from typing import Literal

LanguageId = Literal["python", "javascript", "typescript", "tsx"]
SymbolKind = Literal["function", "method", "class", "type"]
ParseState = Literal["ok", "partial", "unknown"]
MatchMethod = Literal[
    "exact_body",
    "rename_exact_body",
    "move_exact_body",
    "move_rename_exact_body",
    "same_name_path",
    "signature_name_same_file",
    "qualified_tail_moved_edit",
]
ConfidenceBand = Literal["certain", "high", "medium"]


@dataclass(frozen=True, slots=True)
class SymbolObservation:
    kind: SymbolKind
    language: LanguageId
    path: str
    name: str
    qualified_name: str
    parent_qualified_name: str | None
    start_byte: int
    end_byte: int
    start_line: int
    end_line: int
    normalised_signature: str
    signature_hash: str
    body_hash: str
    body_token_count: int
    body_tokens: tuple[str, ...]
    shingles: frozenset[str]
    minhash: tuple[int, ...]
    doc_hash: str | None

    @property
    def key(self) -> str:
        return f"{self.path}:{self.qualified_name}:{self.kind}"


@dataclass(frozen=True, slots=True)
class ParsedBlob:
    blob_oid: str
    parser_version: str
    grammar_version: str
    query_version: str
    language: LanguageId
    state: ParseState
    symbols: tuple[SymbolObservation, ...]
    has_error_nodes: bool
    diagnostics: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MatchEvidence:
    old_key: str
    new_key: str
    old_body_hash: str
    new_body_hash: str
    signature_equal: bool
    name_similarity: float
    shingle_jaccard: float | None
    threshold: float | None


@dataclass(frozen=True, slots=True)
class IdentityMatch:
    old: SymbolObservation
    new: SymbolObservation
    method: MatchMethod
    confidence: ConfidenceBand
    evidence: MatchEvidence


@dataclass(frozen=True, slots=True)
class AmbiguousMatch:
    phase: str
    old_keys: tuple[str, ...]
    new_keys: tuple[str, ...]
    reason: str


@dataclass(frozen=True, slots=True)
class SoftLink:
    old: SymbolObservation
    new: SymbolObservation
    similarity: float


@dataclass(frozen=True, slots=True)
class MatchResult:
    matches: tuple[IdentityMatch, ...]
    births: tuple[SymbolObservation, ...]
    deaths: tuple[SymbolObservation, ...]
    soft_links: tuple[SoftLink, ...]
    ambiguities: tuple[AmbiguousMatch, ...]
