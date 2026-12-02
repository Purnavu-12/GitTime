# Symbol identity thresholds

Status: draft — thresholds are initial guesses, fixture suite not yet built
Last updated: 2026-12-02
Feeds: E2, Symbol Biography
Specified by: `design-notes/0004-symbol-identity.md`

## What it measures

Whether two `SymbolVersion` observations at different commits are the **same symbol**, so a
function can be followed through rename, move, signature change, and rewrite.

**What it does not measure:** semantic equivalence. Two functions can be identical in behaviour and
distinct in identity, and a function can keep its identity through a complete rewrite. Identity here
means continuity of the thing, as a human reading the history would judge it.

## The cost asymmetry that sets every threshold

| Error | Cost | Visible to user? |
|---|---|---|
| False merge | a fabricated biography that reads perfectly | **no** |
| False split | a history with a gap at a rename | **yes** |

So thresholds are set conservatively and the gate is **zero false merges**, ≤10% false splits. All
numbers below err toward splitting.

## Fingerprints

```
qualified_name  module path + enclosing class + name, language-normalised
signature_hash  sha256(arity ‖ ordered parameter TYPES ‖ return type)   — parameter NAMES excluded
body_hash       sha256(token stream, comments and whitespace stripped)
shingles        set of token 5-grams
minhash         64 × 32-bit MinHash sketch of `shingles`, for candidate screening
```

Parameter names excluded because renaming a parameter is not a change of identity; types included
because changing one often is. Comments stripped so that documenting a function does not look like
rewriting it.

## Thresholds

| Cascade step | Metric | Threshold | Basis |
|---|---|---|---|
| exact-body phase | SHA-256 body hash | **unique reciprocal equality within the same language/kind**; changed name/path requires equal signature; cross-file identity requires path-chain evidence; same-file copies cannot steal identity while the original qualified name remains; bodies <12 tokens require unchanged path/name/signature | runs commit-wide before every name-based rule; copied bodies without independent corroboration never continue identity |
| 2 — corroborated same-name edit | Jaccard on shingles | **≥ 0.60**, plus equal signature and kind | name/path alone is never identity evidence |
| 3 — rename with edit | Jaro-Winkler + Jaccard | **name ≥ 0.80, body ≥ 0.30**, plus equal signature and kind | a similar name and arity without retained body evidence is a replacement, not a continuation |
| 4 — rewrite in place | Jaccard on shingles | **≥ 0.60** | a rewrite retaining 60% of 5-grams is recognisably the same routine |
| 5 — moved and edited | Jaccard on shingles | **≥ 0.75** | higher, because the file no longer corroborates |
| soft link | Jaccard on shingles | **≥ 0.40** | below this we assert nothing |
| MinHash screen | estimated Jaccard | **≥ 0.30** | recall-oriented pre-filter; exact Jaccard decides |
| extraction | removed-token overlap | **≥ 0.70** of the new symbol's tokens | distinguishes extraction from coincidence |

Per-language overrides in `engines/e2_symbols/languages/{lang}/thresholds.py`. Python's optional
annotations frequently reduce `signature_hash` to arity alone, weakening step 4 and shifting load
onto step 5 — so Python's step-5 threshold may need to *rise* to hold the false-merge gate.

### Jaccard on 5-grams, specifically

Token 5-grams over 3-grams because 3-grams produce high similarity between any two functions in the
same language (`if ( x == null )` appears everywhere). Over 7-grams because short functions produce
too few shingles to compare. 5 is the usual compromise and is itself a calibration target.

Short-body guard: symbols with fewer than 12 tokens produce unstable Jaccard — a 3-line getter
matches every other 3-line getter. Below 12 tokens, fuzzy Jaccard phases are disabled and only
unique exact-body or corroborated signature matching applies.

## Assumptions

1. E1's rename detection produces a correct `path_chain`. A missed file rename pushes matching down
   to steps 5–6 where it may fall below threshold and split.
2. Tree-sitter parses the file. Syntax errors mid-history are common; a failed parse must yield
   "unknown", never an empty symbol set, or every symbol in the file appears to die.
3. One commit represents one coherent edit. Squashed PRs containing a rename *and* a rewrite of the
   same function are the hardest real case.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Two functions swap names in one commit | two simultaneous false merges | `body_hash` compared before any name comparison — the reason the cascade is ordered as it is |
| Overload sets (TS, `@overload`) | several declarations for one logical function | treat the implementation signature as the symbol; needs fixtures |
| Tiny functions | unstable Jaccard | 12-token floor disables fuzzy steps |
| Reformat-only commit | `body_hash` unchanged by design | whitespace and comments stripped before hashing |
| Parse failure | apparent mass death of every symbol in the file | emit "unknown", carry forward the prior version, flag it |
| Generated files | meaningless churn and spurious matches | path exclusions from `0012` |
| Vendored copies of the same library | identical `body_hash` in several paths | step 3 requires an unchanged name *and* records low confidence; exclusions handle the rest |
| Decorator replacing a function (Python) | the static symbol is not what runs | known gap, stated in the UI rather than guessed |

## Calibration

Fixture repository with 30 known refactorings (enumerated in `0004` §Validation), hand-built so
ground truth exists. Each case asserts the expected lineage outcome and the expected match step.

Procedure: sweep each threshold independently, then jointly over the two that interact (steps 4 and
5), selecting the point that holds **zero false merges** while minimising false splits. Report the
margin — how far the chosen threshold sits from the nearest false merge — because a correct
threshold with no margin will break on the next repo.

## Validation

Gate for tier-1 promotion (`0012`): zero false merges, ≤10% false splits, per language.
Plus 40 manually reviewed symbol histories across 4 public repos, which is slow and is the only way
to find failures the fixtures did not imagine.
