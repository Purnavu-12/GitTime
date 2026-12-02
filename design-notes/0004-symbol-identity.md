# 0004 — Symbol identity across time

Status: accepted
Date: 2026-12-02
Related: 0001 §3 (E2), 0002 §6.1 (Symbol Biography)
Revisit when: false-merge rate exceeds zero on the fixture suite, or a tier-1 language's results
drop below the precision target
Blocks: E2, Symbol Biography (the hero page), `math/symbol-identity.md`

---

## Problem

The hero page is a function's life story. That story only exists if we can follow one function
through rename, move, signature change, body rewrite, extraction, and inlining — across tens of
thousands of commits.

Git does not track this. Git tracks files, and only approximately: rename detection is a
similarity heuristic, and git has no concept of a function at all. Everything in a biography above
"here are some commits that touched this file" is something E2 has to construct.

If E2 is wrong, the page is wrong in the worst available way: fluently and invisibly.

## The asymmetry that drives every threshold

Two error modes, wildly different costs:

| Error | What the user sees | Detectable by the user? |
|---|---|---|
| **False merge** — two distinct functions treated as one | a coherent biography describing the life of a thing that never existed | **No.** It reads perfectly |
| **False split** — one function treated as two | a biography that begins abruptly at a rename, with the earlier life missing | **Yes.** The gap is visible |

A false merge is a fabricated history, which is the exact sin `IDENTITY.md` forbids. A false split
is an incomplete history, which is recoverable — we can render a soft "this appears to continue
`resolveToken()`" link and let the user confirm.

**So E2 optimises precision over recall, and every threshold is set conservatively.** Target:
**zero false merges** on the fixture suite, **≤ 10% false splits**. We would rather show a gap and
offer a guess than tell a confident lie.

## Fingerprints

Computed per `SymbolVersion` at parse time:

```
qualified_name   module path + class + name, language-normalised
signature_hash   sha256(arity + ordered parameter TYPES + return type)   — names excluded
body_hash        sha256(token stream, comments and whitespace stripped)
shingle_set      set of 5-gram token shingles (for Jaccard)
path_chain       file's rename lineage from E1
doc_hash         sha256(normalised docstring), used only as a tie-breaker
```

Parameter *names* are excluded from `signature_hash` because renaming a parameter is not a change
of identity, while changing its type often is. Comments are stripped from `body_hash` so that
documenting a function does not look like rewriting it.

## Matching cascade

For each commit, for each touched file, we diff the previous and current symbol sets and run the
cascade from highest confidence down. First match wins; each step records *how* it matched, which
is what lets a biography say "renamed — matched on identical body".

| # | Condition | Interpretation | Confidence |
|---|---|---|---|
| 1 | same `qualified_name` and same path | ordinary edit | certain |
| 2 | same `body_hash`, path within `path_chain` | pure move | certain |
| 3 | same `body_hash`, different path outside the chain, name unchanged | move across files | high |
| 4 | same `signature_hash` + name similarity ≥ 0.80 (Jaro-Winkler) + same file | rename | high |
| 5 | Jaccard(shingles) ≥ 0.60 + same file + removal and addition in the same hunk | rewrite-in-place | medium |
| 6 | Jaccard(shingles) ≥ 0.75 + same `qualified_name` tail, any file | moved and edited | medium |
| — | otherwise | **new symbol**, plus a `derived_from` soft link if best candidate ≥ 0.40 | — |

Thresholds are configuration in one module, justified in `math/symbol-identity.md`, and calibrated
per language — Python's dynamism and TypeScript's overloads do not behave alike.

### Candidate restriction (the reason this is affordable)

Naively this is O(symbols²) per commit. The candidate set for a disappeared symbol is restricted to:
symbols in the same file · symbols in files in its `path_chain` · symbols anywhere in the commit
sharing its `qualified_name` tail · symbols added in the same commit.

That last clause is what catches "extracted into a new file in the same PR", which is the common
real-world refactor. Everything stays bounded by the size of the commit, not the size of the repo.

## Splits, merges, and extraction

These are not identity *continuations* — they are lineage, and conflating them is a false merge.
They get explicit edges:

```
SymbolLineage(from_symbol, to_symbol, kind, commit_sha, confidence, evidence)
  kind ∈ extracted_from | inlined_into | split_into | merged_from | renamed_from
```

Detection: a symbol whose body shrinks substantially in the same commit that adds a new symbol
whose body is a high-Jaccard subset of the removed tokens is an **extraction**. The reverse is an
**inline**.

This turns into one of the better moments in the hero page. `verifySignature()` opening with
"extracted from `resolveAuthToken()` in PR #1204, which was itself created after the Mar 2021 auth
incident" is the product working — the biography branches instead of starting from nothing, and the
`▲` structural marker from `0002` §6.1 renders the branch point.

## Scale and caching

- Parse only files touched by the commit. Cache ASTs and symbol sets by `blob_sha` — unchanged
  files are free forever, and across a repo's history most files are unchanged in most commits.
- Store `SymbolVersion` rows only when a fingerprint changes, not per commit per symbol. A function
  untouched for 400 commits has one row, not 400.
- Shingle sets are expensive to store; keep a 64-bit MinHash sketch for candidate screening and
  recompute exact Jaccard only for the shortlist.
- The cascade is per-commit and order-dependent, so E2 is single-threaded per repo but
  parallel across repos. Worth noting before someone tries to shard it by commit range.

## Validation

**Fixture suite** — a hand-built git repository with 30 known refactorings, each with a recorded
expected outcome: plain rename, move, move+rename, extract, inline, split into two, merge two into
one, parameter reorder, parameter type change, parameter rename, return type change, reformat-only,
comment-only, rename a parameter *and* reformat, revert-then-reapply, rename a file and a function
in one commit, two functions swapping names (the adversarial case), overload added, decorator
added, generated-file churn.

Hand-built rather than cloned, because we need ground truth and real repos do not come with it.

Gate: **zero false merges**, ≤ 10% false splits, on every language tier-1.
The name-swap case is the one that breaks naive implementations — two functions exchanging names in
one commit will match each other on name similarity and produce two false merges simultaneously.
Step 2 (`body_hash` before any name comparison) is what saves it, which is why the cascade is
ordered the way it is rather than most-specific-last.

**Real-repo spot check** — 40 manually verified symbol histories across 4 public repos, reviewed by
a human. Slow, unavoidable, and the only way to find the failure modes the fixtures do not imagine.

## Open questions

- **Overloads.** TypeScript overload sets and Python `@overload` produce several declarations for
  one logical function. Lean toward treating the implementation signature as the symbol and the
  overloads as attributes of it, but this needs fixtures first.
- **Anonymous and inline functions.** Arrow functions assigned to consts have names; genuinely
  anonymous callbacks do not. Proposal: track them only as part of their enclosing symbol, and
  never give them a biography page.
- **Generated code.** High churn, meaningless history, and it will dominate hotspot rankings.
  Handled by path exclusion, same mechanism as `math/cochange-coupling.md`'s vendored-directory
  problem.
- **Python dynamic definitions.** Functions created by decorators or metaclasses are invisible to a
  static parse. Accept the gap and say so in the UI rather than guessing.
- **Vendored dependency directories** committed into the repo — exclusion config.

## Rejected alternatives

- **Rely on `git log --follow`.** File-level only, single-path, and it silently gives up at
  ambiguous renames. Useless above the file granularity we need.
- **Embedding similarity for identity.** Semantically clever, non-deterministic, unexplainable, and
  it would make a biography unreproducible between runs. Embeddings belong in E7 retrieval, where
  being approximately right is fine. Identity needs to be exactly reproducible.
- **Ask an LLM to match symbols.** Expensive at commit scale, non-deterministic, and it puts a
  fabrication risk directly into the data layer rather than the presentation layer.
- **Optimise recall over precision.** Produces longer, richer, occasionally fictional biographies.
  Precisely the failure the product cannot survive.
