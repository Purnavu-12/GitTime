from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser, Query, QueryCursor

from gittime_e2.errors import GrammarQueryError, UnsupportedLanguage
from gittime_e2.facts import LanguageId, ParsedBlob, ParseState, SymbolKind, SymbolObservation
from gittime_e2.fingerprints import digest, make_minhash, make_shingles
from gittime_e2.languages import language_for_path, module_name

PARSER_VERSION = version("tree-sitter")
QUERY_VERSION = "1"
_QUERY_ROOT = Path(__file__).with_name("queries")
_LANGUAGES: dict[LanguageId, Language] = {
    "python": Language(tree_sitter_python.language()),
    "javascript": Language(tree_sitter_javascript.language()),
    "typescript": Language(tree_sitter_typescript.language_typescript()),
    "tsx": Language(tree_sitter_typescript.language_tsx()),
}
_GRAMMAR_PACKAGES: dict[LanguageId, str] = {
    "python": "tree-sitter-python",
    "javascript": "tree-sitter-javascript",
    "typescript": "tree-sitter-typescript",
    "tsx": "tree-sitter-typescript",
}


def _text(node: Node, source: bytes) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _leaf_tokens(node: Node, source: bytes) -> tuple[str, ...]:
    tokens: list[str] = []
    stack = [node]
    while stack:
        current = stack.pop()
        if current.type == "comment":
            continue
        children = current.children
        if not children:
            value = _text(current, source).strip()
            if value:
                tokens.append(value)
            continue
        stack.extend(reversed(children))
    return tuple(tokens)


def _query_name(language: LanguageId) -> str:
    return "typescript" if language in {"typescript", "tsx"} else language


def _load_query(language: LanguageId) -> Query:
    query_path = _QUERY_ROOT / f"{_query_name(language)}.scm"
    try:
        return Query(_LANGUAGES[language], query_path.read_text())
    except (OSError, ValueError) as error:
        raise GrammarQueryError(f"Could not load {language} symbol query: {error}") from error


def _symbol_kind(node: Node) -> SymbolKind:
    if node.type in {"class_definition", "class_declaration"}:
        return "class"
    if node.type in {"interface_declaration", "type_alias_declaration", "enum_declaration"}:
        return "type"
    parent = node.parent
    while parent is not None:
        if parent.type in {"class_definition", "class_declaration"}:
            return "method"
        if parent.type in {
            "function_definition",
            "function_declaration",
            "generator_function_declaration",
            "method_definition",
        }:
            break
        parent = parent.parent
    return "method" if node.type == "method_definition" else "function"


def _node_name(node: Node, source: bytes) -> str | None:
    for field in ("name", "key"):
        name = node.child_by_field_name(field)
        if name is not None:
            return _text(name, source)
    if node.named_children and node.named_children[0].type in {
        "identifier",
        "property_identifier",
        "type_identifier",
        "string",
    }:
        return _text(node.named_children[0], source).strip("\"'")
    return None


def _ancestors(node: Node, source: bytes) -> tuple[str, ...]:
    names: list[str] = []
    parent = node.parent
    while parent is not None:
        if parent.type in {
            "class_definition",
            "class_declaration",
            "function_definition",
            "function_declaration",
            "generator_function_declaration",
            "method_definition",
            "variable_declarator",
            "pair",
            "internal_module",
            "module",
        }:
            name = _node_name(parent, source)
            if name:
                names.append(name)
        parent = parent.parent
    names.reverse()
    return tuple(names)


def _find_type(node: Node) -> Node | None:
    direct = node.child_by_field_name("type") or node.child_by_field_name("return_type")
    if direct is not None:
        return direct
    for child in node.named_children:
        if child.type in {"type", "type_annotation"}:
            return child
        nested = child.child_by_field_name("type")
        if nested is not None:
            return nested
    return None


def _signature(node: Node, source: bytes) -> str:
    target = node
    if node.type == "variable_declarator":
        target = node.child_by_field_name("value") or node
    parameters = target.child_by_field_name("parameters")
    parameter_shapes: list[str] = []
    if parameters is not None:
        for parameter in parameters.named_children:
            type_node = _find_type(parameter)
            type_shape = "?" if type_node is None else " ".join(_leaf_tokens(type_node, source))
            marker = ""
            if "splat" in parameter.type or "rest" in parameter.type:
                marker = "rest:"
            if "optional" in parameter.type:
                marker += "optional:"
            parameter_shapes.append(f"{marker}{type_shape}")
    return_node = target.child_by_field_name("return_type") or target.child_by_field_name("type")
    return_shape = "?" if return_node is None else " ".join(_leaf_tokens(return_node, source))
    return (
        f"arity={len(parameter_shapes)};params={'|'.join(parameter_shapes)};return={return_shape}"
    )


def _body_node(node: Node) -> Node:
    target = node
    if node.type == "variable_declarator":
        target = node.child_by_field_name("value") or node
    return target.child_by_field_name("body") or target.child_by_field_name("value") or target


def _is_python_doc_statement(node: Node) -> bool:
    return (
        node.type == "expression_statement"
        and bool(node.named_children)
        and node.named_children[0].type in {"string", "concatenated_string"}
    )


def _body_tokens(node: Node, source: bytes, language: LanguageId) -> tuple[str, ...]:
    body = _body_node(node)
    if language == "python" and body.type == "block" and body.named_children:
        first = body.named_children[0]
        if _is_python_doc_statement(first):
            tokens: list[str] = []
            for child in body.children:
                if child == first:
                    continue
                tokens.extend(_leaf_tokens(child, source))
            return tuple(tokens)
    return _leaf_tokens(body, source)


def _doc_hash(node: Node, source: bytes, language: LanguageId) -> str | None:
    if language != "python":
        return None
    body = node.child_by_field_name("body")
    if body is None or not body.named_children:
        return None
    first = body.named_children[0]
    if not _is_python_doc_statement(first):
        return None
    value = first.named_children[0]
    return digest(" ".join(_leaf_tokens(value, source)))


def _observation(
    *,
    node: Node,
    name_node: Node,
    path: str,
    source: bytes,
    language: LanguageId,
) -> SymbolObservation:
    name = _text(name_node, source)
    ancestors = _ancestors(node, source)
    module = module_name(path, language)
    parts = (module, *ancestors, name)
    qualified_name = ".".join(part for part in parts if part)
    parent_qualified_name = ".".join(parts[:-1]) if len(parts) > 1 else None
    body_tokens = _body_tokens(node, source, language)
    shingles = make_shingles(body_tokens)
    signature = _signature(node, source)
    return SymbolObservation(
        kind=_symbol_kind(node),
        language=language,
        path=path.replace("\\", "/"),
        name=name,
        qualified_name=qualified_name,
        parent_qualified_name=parent_qualified_name,
        start_byte=node.start_byte,
        end_byte=node.end_byte,
        start_line=node.start_point.row + 1,
        end_line=node.end_point.row + 1,
        normalised_signature=signature,
        signature_hash=digest(signature),
        body_hash=digest("\x1f".join(body_tokens)),
        body_token_count=len(body_tokens),
        body_tokens=body_tokens,
        shingles=shingles,
        minhash=make_minhash(shingles),
        doc_hash=_doc_hash(node, source, language),
    )


def parse_blob(*, blob_oid: str, path: str, source: bytes) -> ParsedBlob:
    language = language_for_path(path)
    if language is None:
        raise UnsupportedLanguage(f"No E2 language support for {path}")
    parser = Parser(_LANGUAGES[language])
    tree = parser.parse(source)
    grammar_version = version(_GRAMMAR_PACKAGES[language])
    if tree is None:
        return ParsedBlob(
            blob_oid=blob_oid,
            parser_version=PARSER_VERSION,
            grammar_version=grammar_version,
            query_version=QUERY_VERSION,
            language=language,
            state="unknown",
            symbols=(),
            has_error_nodes=True,
            diagnostics=("Parser returned no tree",),
        )

    diagnostics: list[str] = []
    observations: list[SymbolObservation] = []
    seen: set[tuple[int, int, str]] = set()
    for _, captures in QueryCursor(_load_query(language)).matches(tree.root_node):
        nodes = captures.get("symbol.node", [])
        names = captures.get("symbol.name", [])
        if len(nodes) != 1 or len(names) != 1:
            diagnostics.append("Symbol query returned an incomplete match")
            continue
        node, name_node = nodes[0], names[0]
        key = (node.start_byte, node.end_byte, node.type)
        if key in seen:
            continue
        seen.add(key)
        if node.has_error or node.is_missing:
            diagnostics.append(f"Skipped damaged {node.type} at line {node.start_point.row + 1}")
            continue
        observations.append(
            _observation(
                node=node,
                name_node=name_node,
                path=path,
                source=source,
                language=language,
            )
        )

    observations.sort(
        key=lambda symbol: (symbol.start_byte, symbol.end_byte, symbol.qualified_name)
    )
    has_errors = tree.root_node.has_error
    state: ParseState
    if has_errors and not observations:
        state = "unknown"
        diagnostics.append("Syntax damage prevented reliable symbol extraction")
    elif has_errors:
        state = "partial"
    else:
        state = "ok"
    return ParsedBlob(
        blob_oid=blob_oid,
        parser_version=PARSER_VERSION,
        grammar_version=grammar_version,
        query_version=QUERY_VERSION,
        language=language,
        state=state,
        symbols=tuple(observations),
        has_error_nodes=has_errors,
        diagnostics=tuple(diagnostics),
    )
