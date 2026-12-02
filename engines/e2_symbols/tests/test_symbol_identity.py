from __future__ import annotations

from collections.abc import Callable

import pytest

from gittime_e2 import language_for_path, match_symbols, parse_blob
from gittime_e2.errors import UnsupportedLanguage
from gittime_e2.facts import SymbolObservation

SourcePair = tuple[str, str]


def symbols(path: str, source: str) -> tuple[SymbolObservation, ...]:
    return parse_blob(blob_oid="fixture", path=path, source=source.encode()).symbols


def function(symbol_set: tuple[SymbolObservation, ...], name: str) -> SymbolObservation:
    return next(symbol for symbol in symbol_set if symbol.name == name and symbol.kind != "class")


def python_pair(alpha_name: str = "alpha", beta_name: str = "beta") -> SourcePair:
    return (
        f"""def {alpha_name}(values: list[int]) -> int:
    total = 0
    for value in values:
        total = total + value
    return total
""",
        f"""def {beta_name}(values: list[int]) -> int:
    result = 1
    for value in values:
        result = result * value
    return result
""",
    )


def javascript_pair(alpha_name: str = "alpha", beta_name: str = "beta") -> SourcePair:
    return (
        f"""function {alpha_name}(values) {{
  let total = 0;
  for (const value of values) {{ total = total + value; }}
  return total;
}}
""",
        f"""function {beta_name}(values) {{
  let result = 1;
  for (const value of values) {{ result = result * value; }}
  return result;
}}
""",
    )


def typescript_pair(alpha_name: str = "alpha", beta_name: str = "beta") -> SourcePair:
    return (
        f"""function {alpha_name}(values: number[]): number {{
  let total = 0;
  for (const value of values) {{ total = total + value; }}
  return total;
}}
""",
        f"""function {beta_name}(values: number[]): number {{
  let result = 1;
  for (const value of values) {{ result = result * value; }}
  return result;
}}
""",
    )


LANGUAGES: tuple[tuple[str, Callable[..., SourcePair]], ...] = (
    ("module.py", python_pair),
    ("module.js", javascript_pair),
    ("module.ts", typescript_pair),
)


@pytest.mark.parametrize(("path", "builder"), LANGUAGES)
def test_name_swap_follows_unique_bodies_before_names(
    path: str, builder: Callable[..., SourcePair]
) -> None:
    alpha, beta = builder()
    previous = symbols(path, alpha + "\n" + beta)
    swapped = symbols(path, builder("beta", "alpha")[0] + "\n" + builder("beta", "alpha")[1])

    result = match_symbols(previous, swapped)
    pairs = {(match.old.name, match.new.name, match.method) for match in result.matches}

    assert pairs == {
        ("alpha", "beta", "rename_exact_body"),
        ("beta", "alpha", "rename_exact_body"),
    }
    assert result.births == ()
    assert result.deaths == ()

    reversed_result = match_symbols(reversed(previous), reversed(swapped))
    assert [(match.old.name, match.new.name) for match in reversed_result.matches] == [
        (match.old.name, match.new.name) for match in result.matches
    ]


@pytest.mark.parametrize(("path", "builder"), LANGUAGES)
def test_same_name_complete_replacement_splits(
    path: str, builder: Callable[..., SourcePair]
) -> None:
    old_alpha, _ = builder()
    _, replacement = builder("unused", "alpha")

    result = match_symbols(symbols(path, old_alpha), symbols(path, replacement))

    assert result.matches == ()
    assert [symbol.name for symbol in result.deaths] == ["alpha"]
    assert [symbol.name for symbol in result.births] == ["alpha"]


@pytest.mark.parametrize(("path", "builder"), LANGUAGES)
def test_rename_with_edit_uses_signature_and_name_similarity(
    path: str, builder: Callable[..., SourcePair]
) -> None:
    old_alpha, _ = builder("resolveToken", "unused")
    edited, _ = builder("resolveAuthToken", "unused")
    edited = edited.replace("total = total + value", "total += value")

    result = match_symbols(symbols(path, old_alpha), symbols(path, edited))

    assert len(result.matches) == 1
    assert result.matches[0].method == "signature_name_same_file"
    assert result.matches[0].old.name == "resolveToken"
    assert result.matches[0].new.name == "resolveAuthToken"


@pytest.mark.parametrize(("path", "builder"), LANGUAGES)
def test_duplicate_exact_bodies_are_ambiguous_not_guessed(
    path: str, builder: Callable[..., SourcePair]
) -> None:
    body, _ = builder("alpha", "unused")
    old = symbols(path, body + "\n" + body.replace("alpha", "beta", 1))
    new = symbols(
        path,
        body.replace("alpha", "gamma", 1) + "\n" + body.replace("alpha", "delta", 1),
    )

    result = match_symbols(old, new)

    assert result.matches == ()
    assert len(result.births) == 2
    assert len(result.deaths) == 2
    assert any(ambiguity.phase == "exact_body" for ambiguity in result.ambiguities)


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    (
        (
            "package/module.py",
            "class Box:\n    def value(self, x: int) -> int:\n        return x + 1\n",
            {("class", "package.module.Box"), ("method", "package.module.Box.value")},
        ),
        (
            "src/module.js",
            "class Box { value(x) { return x + 1; } }\nconst top = (x) => x + 1;\n",
            {
                ("class", "src.module.Box"),
                ("method", "src.module.Box.value"),
                ("function", "src.module.top"),
            },
        ),
        (
            "src/module.ts",
            "interface Value { id: string }\nfunction top(x: number): number { return x + 1; }\n",
            {("type", "src.module.Value"), ("function", "src.module.top")},
        ),
        (
            "src/view.tsx",
            "export function View(x: {name: string}) { return <div>{x.name}</div>; }\n",
            {("function", "src.view.View")},
        ),
    ),
)
def test_parser_extracts_stable_qualified_names(
    path: str, source: str, expected: set[tuple[str, str]]
) -> None:
    parsed = parse_blob(blob_oid="fixture", path=path, source=source.encode())
    assert parsed.state == "ok"
    assert {(symbol.kind, symbol.qualified_name) for symbol in parsed.symbols} == expected


def test_damaged_parse_is_unknown_not_mass_death() -> None:
    parsed = parse_blob(blob_oid="broken", path="broken.py", source=b"def broken(:\n")
    assert parsed.state == "unknown"
    assert parsed.symbols == ()
    assert parsed.has_error_nodes


def test_comment_and_format_only_change_preserves_body_hash() -> None:
    before = symbols(
        "module.py",
        """def calculate(values):
    total = 0
    for value in values:
        total += value
    return total
""",
    )
    after = symbols(
        "module.py",
        """def calculate(values):
    # explain the fold
    total=0
    for value in values:
        total += value
    return total
""",
    )
    result = match_symbols(before, after)
    assert len(result.matches) == 1
    assert result.matches[0].method == "exact_body"


def test_tiny_bodies_do_not_fuzzy_match() -> None:
    before = symbols("module.py", "def value(x):\n    return x + 1\n")
    after = symbols("module.py", "def value(x):\n    return x * 9\n")
    result = match_symbols(before, after)
    assert result.matches == ()


def test_language_routing_excludes_declaration_files() -> None:
    assert language_for_path("src/api.d.ts") is None
    assert language_for_path("src/api.ts") == "typescript"
    with pytest.raises(UnsupportedLanguage):
        parse_blob(blob_oid="x", path="src/api.d.ts", source=b"declare function api(): void")


def test_similar_name_and_signature_without_body_evidence_splits() -> None:
    before = symbols(
        "auth.py",
        """def resolveToken(values: list[int]) -> int:
    total = 0
    for value in values:
        total = total + value
    return total
""",
    )
    after = symbols(
        "auth.py",
        """def resolveAuthToken(values: list[int]) -> int:
    output = 1000
    for value in reversed(values):
        output = output - value * value
    return output if output > 0 else -1
""",
    )
    result = match_symbols(before, after)
    assert result.matches == ()
    assert len(result.births) == len(result.deaths) == 1


def test_exact_body_never_crosses_symbol_kind() -> None:
    old = symbols("module.py", "class Old:\n    pass\n")
    new = symbols("module.py", "def New():\n    pass\n")
    result = match_symbols(old, new)
    assert result.matches == ()
    assert result.births[0].kind == "function"
    assert result.deaths[0].kind == "class"


def test_object_and_namespace_owners_are_part_of_qualified_name() -> None:
    javascript = symbols(
        "module.js",
        "const a = { run() { return 1; } };\nconst b = { run() { return 2; } };\n",
    )
    typescript = symbols(
        "module.ts",
        "namespace A { export function run() { return 1; } }\n"
        "namespace B { export function run() { return 2; } }\n",
    )
    assert {symbol.qualified_name for symbol in javascript if symbol.name == "run"} == {
        "module.a.run",
        "module.b.run",
    }
    assert {symbol.qualified_name for symbol in typescript if symbol.name == "run"} == {
        "module.A.run",
        "module.B.run",
    }


def test_python_docstring_changes_doc_hash_not_body_identity() -> None:
    before = function(symbols("module.py", "def value(x):\n    return x + 1\n"), "value")
    after = function(
        symbols(
            "module.py",
            'def value(x):\n    "Return the incremented value."\n    return x + 1\n',
        ),
        "value",
    )
    assert before.body_hash == after.body_hash
    assert before.doc_hash is None
    assert after.doc_hash is not None
    result = match_symbols((before,), (after,))
    assert result.matches[0].method == "exact_body"


def test_new_side_reciprocal_tie_is_explicitly_ambiguous() -> None:
    body = """    total = 0
    for value in values:
        total = total + value
    return total
"""
    old = symbols(
        "module.py",
        f"def resolveTokenA(values):\n{body}\ndef resolveTokenB(values):\n{body}",
    )
    new = symbols(
        "module.py",
        """def resolveTokenC(values):
    total = 0
    for value in values:
        total += value
    return total
""",
    )
    result = match_symbols(old, new)
    assert result.matches == ()
    assert any(
        ambiguity.reason == "New symbol has tied best candidates"
        for ambiguity in result.ambiguities
    )


def test_tsx_identity_transition_uses_exact_body() -> None:
    before = symbols(
        "view.tsx",
        "export function UserCard(x: {name: string}) { return <div>{x.name}</div>; }\n",
    )
    after = symbols(
        "view.tsx",
        "export function ProfileCard(x: {name: string}) { return <div>{x.name}</div>; }\n",
    )
    result = match_symbols(before, after)
    assert [(match.old.name, match.new.name, match.method) for match in result.matches] == [
        ("UserCard", "ProfileCard", "rename_exact_body")
    ]


def test_parameter_binding_names_are_excluded_from_signature() -> None:
    before = function(
        symbols("module.ts", "function value(input: number): number { return input + 1; }"),
        "value",
    )
    after = function(
        symbols("module.ts", "function value(item: number): number { return item + 1; }"),
        "value",
    )
    assert before.signature_hash == after.signature_hash


def test_unique_stub_body_cannot_move_between_unrelated_symbols() -> None:
    old = symbols(
        "accounts.py",
        "def disable_account(user):\n    raise NotImplementedError\n",
    )
    new = symbols(
        "reports.py",
        "def export_report(report, format, destination):\n    raise NotImplementedError\n",
    )
    result = match_symbols(old, new)
    assert result.matches == ()
    assert len(result.births) == len(result.deaths) == 1
    assert any(
        "path chain" in ambiguity.reason or "too small" in ambiguity.reason
        for ambiguity in result.ambiguities
    )


def test_copied_long_body_cannot_create_cross_file_move_and_rename() -> None:
    body = """    total = 0
    for value in values:
        total = total + value
    if total < 0:
        total = abs(total)
    return total
"""
    old = symbols("billing.py", f"def calculate_invoice(values):\n{body}")
    new = symbols(
        "reports.py",
        f"def export_summary(rows, destination, format):\n{body}",
    )
    result = match_symbols(old, new)
    assert result.matches == ()
    assert any("path chain" in item.reason for item in result.ambiguities)


def test_moved_edit_requires_signature_compatibility() -> None:
    old = symbols(
        "old.py",
        """def process(values):
    total = 0
    for value in values:
        total = total + value
    return total
""",
    )
    new = symbols(
        "new.py",
        """def process(rows, destination, format):
    total = 0
    for value in rows:
        total = total + value
    return total
""",
    )
    result = match_symbols(old, new)
    assert result.matches == ()


def test_cross_file_exact_move_requires_and_accepts_e1_path_chain() -> None:
    source = """def process(values):
    total = 0
    for value in values:
        total = total + value
    return total
"""
    old = symbols("old.py", source)
    new = symbols("new.py", source)
    without_chain = match_symbols(old, new)
    with_chain = match_symbols(old, new, path_chains=(("old.py", "new.py"),))
    assert without_chain.matches == ()
    assert with_chain.matches[0].method == "move_exact_body"


def test_same_file_copy_does_not_steal_identity_from_edited_original() -> None:
    original = """def calculate_invoice(values):
    total = 0
    for value in values:
        total = total + value
    if total < 0:
        total = abs(total)
    return total
"""
    current = original.replace("    return total\n", "    total = total + 0\n    return total\n")
    copied = original.replace("calculate_invoice", "archived_calculation", 1)
    result = match_symbols(symbols("billing.py", original), symbols("billing.py", current + copied))
    assert [(match.old.name, match.new.name) for match in result.matches] == [
        ("calculate_invoice", "calculate_invoice")
    ]
    assert [symbol.name for symbol in result.births] == ["archived_calculation"]


def test_owner_copy_does_not_move_method_identity() -> None:
    original = """class A:
    def run(self, values):
        total = 0
        for value in values:
            total = total + value
        if total < 0:
            total = abs(total)
        if total > 1000:
            total = 1000
        return total
"""
    current = original.replace(
        "        return total\n", "        total = total + 0\n        return total\n"
    )
    copied = original.replace("class A", "class B", 1)
    result = match_symbols(symbols("module.py", original), symbols("module.py", current + copied))
    method_pairs = [
        (match.old.qualified_name, match.new.qualified_name)
        for match in result.matches
        if match.old.kind == "method"
    ]
    assert method_pairs == [("module.A.run", "module.A.run")]
    assert any(symbol.qualified_name == "module.B.run" for symbol in result.births)


def test_similarly_named_copy_cannot_reenter_through_rename_phase() -> None:
    old = symbols(
        "billing.py",
        """def calculate_invoice(values):
    total = 0
    for value in values:
        total = total + value
    if total < 0:
        total = abs(total)
    return total
""",
    )
    current = symbols(
        "billing.py",
        """def calculate_invoice(values):
    output = 1000
    for value in reversed(values):
        output = output - value * value
    return output if output > 0 else -1

def calculate_invoice_v2(values):
    total = 0
    for value in values:
        total = total + value
    if total < 0:
        total = abs(total)
    return total
""",
    )
    result = match_symbols(old, current)
    assert result.matches == ()
    assert any("treat as a copy" in item.reason for item in result.ambiguities)


def test_owner_scoped_copy_cannot_reenter_through_rename_phase() -> None:
    old = symbols(
        "billing.py",
        """class A:
    def calculate_invoice(self, values):
        total = 0
        for value in values:
            total = total + value
        return total
""",
    )
    current = symbols(
        "billing.py",
        """class A:
    def calculate_invoice(self, values):
        output = 1000
        for value in reversed(values):
            output = output - value * value
        return output

class B:
    def calculate_invoice_v2(self, values):
        total = 0
        for value in values:
            total = total + value
        return total
""",
    )
    result = match_symbols(old, current)
    method_matches = [match for match in result.matches if match.old.kind == "method"]
    assert method_matches == []
    assert any("treat as a copy" in item.reason for item in result.ambiguities)
