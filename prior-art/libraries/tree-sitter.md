# tree-sitter

Category: library — adopted for E2 (symbols) and E5 (dependency graph)
URL: https://tree-sitter.github.io
Licence: MIT (core) — **grammars vary, check each**
Last reviewed: 2026-12-02
Decision: **adopted** (`design-notes/0001` §3, `0012`)

## What it does

An incremental parser generator producing concrete syntax trees, with a query language (`.scm`
files, S-expression patterns) for extracting nodes. Grammars exist for most mainstream languages.

## Why it is the only viable choice for us

The decisive property is **error tolerance**. Tree-sitter parses incomplete and syntactically
invalid code and still produces a usable tree with error nodes. Historical analysis lives in
exactly that situation: we parse arbitrary commits from a repository's past, many of which do not
compile, reference dependencies that are not installed, and sit mid-refactor.

Everything else follows from it:

- **No build required.** We never have to resolve dependencies or run a toolchain at an arbitrary
  historical commit — which is what rules out the LSP approach (`0012` §Rejected).
- **Fast enough per file** that parsing only the files a commit touched, with ASTs cached by
  `blob_sha`, keeps ingestion affordable.
- **Queries are data.** Adding a language is two `.scm` files plus normalisation, not a new
  analyser, which is what makes `0012`'s tier system practical.
- **Same grammar family across languages**, so our symbol extraction code is mostly shared.

## What it does worse than the alternatives

- **No semantic resolution.** Tree-sitter gives syntax, not types or symbol resolution. A call to
  `process()` is a call to an identifier named `process`; which `process` it resolves to is our
  problem. This is the main source of imprecision in E5's dependency edges, and it is why
  `math/blast-radius.md` cannot claim precision a type-aware analyser would have.
- **No cross-file understanding.** Import resolution is ours to write per language, including path
  aliases, barrel re-exports, and monorepo workspace resolution.
- **Dynamic constructs are invisible.** Python decorators that replace functions, runtime-generated
  methods, `eval`. `0004` accepts and labels these gaps rather than guessing.
- **Grammar quality varies.** Mainstream grammars are solid; long-tail ones are not, which is one
  reason `0012` gates tier promotion on a fixture suite rather than on "it parses".

## Licence caution

Core is MIT. **Individual grammars carry their own licences** and are separate repositories. Each
grammar gets a row in `prior-art/README.md`'s licence table before adoption — the default
assumption that "tree-sitter is MIT, therefore the grammar is MIT" is wrong often enough to matter.

Grammar versions are pinned. A grammar upgrade changes node names and silently breaks `.scm`
queries, so upgrades require re-running the `0012` fixture suite.

## Rejected alternatives

| Approach | Why not |
|---|---|
| Language servers (LSP) | far more accurate, requires a working build at every historical commit — impossible |
| Compiler front ends (tsc, ast) | same build requirement, plus one integration per language |
| Regex symbol extraction | works everywhere, produces wrong symbols, poisons the biographies |
| ctags / universal-ctags | cheap and coarse; no dependency edges, no structural detail |
| An LLM for parsing | non-deterministic, expensive at commit scale, and puts fabrication risk in the data layer |
