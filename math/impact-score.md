# Architectural impact score

Status: draft — weights uncalibrated
Last updated: 2026-12-02
Feeds: Timeline impact slider, snapshot triggers (`0006`), Decision Ledger ranking (`0010`), era detection

## What it measures

How much a `Change` **constrains future work** — the degree to which it set a direction rather than
moved code around.

**What it does not measure:** effort, size, or quality. A 4,000-line formatting commit scores near
zero. A six-line change swapping a serialisation format scores high. This inversion relative to
intuition is the entire point, and it is what stops the Decision Ledger from filling with noise.

## Derivation

Each signal normalised to [0,1] per repo (so a repo with 50 modules and one with 5,000 are
comparable), then weighted:

```
impact = Σ wᵢ · sᵢ        clipped to [0,1]

s₁ module boundary created or removed          w₁ = 0.18
s₂ module-level dependency added or removed    w₂ = 0.16
s₃ public interface changed                    w₃ = 0.15
   (exported signature, API route, DB schema, event, CLI flag)
s₄ new third-party library adopted or dropped  w₄ = 0.14
s₅ config / infrastructure change              w₅ = 0.12
   (CI, container, runtime version, build tool)
s₆ cross-cutting edit: small change, many files, same shape   w₆ = 0.10
s₇ directory restructure / mass move           w₇ = 0.08
s₈ revert of a prior high-impact change        w₈ = 0.07
```

### Normalisation

`s₁`, `s₂`, `s₇` scale by repo size: `s = min(1, affected / (k · log₂(modules)))`. Linear scaling
would make any change in a small repo look architectural and any change in a monorepo look trivial.

`s₆` is the subtle one: `s₆ = min(1, files_touched / 40) · (1 − mean_hunk_size / 20)`. A convention
adoption touches many files with tiny hunks. A mass rename touches many files with tiny hunks too,
which is why `s₆` alone is never enough and the combination with `s₃` or `s₄` is what signals a
decision.

### Explicitly zero-weighted

Lines changed. Files changed, on its own. Commit count. Author seniority. Time of day. Review
comment count. All correlate with effort or process rather than consequence, and every naive
version of this score is dominated by the first two.

## Assumptions

1. Module boundaries are detectable, which requires tier-1 or tier-2 language support (`0012`).
   Tier-3 repos get impact from `s₄`, `s₅`, `s₇`, `s₈` only — manifest, infra, and structure
   signals, which are language-agnostic — and the score is labelled partial.
2. "Public interface" is identifiable. Clear for exported TypeScript and API route definitions,
   murky for Python where everything is importable. Python uses `__all__`, absence of a leading
   underscore, and whether anything outside the module actually imports it.
3. One `Change` is one intent, inherited from `cochange-coupling.md`.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Automated dependency bumps (Dependabot) | fires `s₄` constantly | bot authors excluded from `s₄`; version-only manifest diffs excluded |
| Monorepo tooling churn | `s₅` fires on every CI tweak | `s₅` requires a semantic change, not a value change, in the config |
| Initial commit / repo import | everything is "new", so impact saturates | first commit and bulk imports (>P99 file count) excluded entirely |
| Generated API clients regenerated | `s₃` fires on a mechanical regeneration | generated-path exclusions (`0012`) |
| Vendoring a library into the repo | reads as `s₁` + `s₂` + `s₇` at once | exclusions, plus a specific "vendored directory added" classification |
| Squash merges bundling unrelated work | one score for several decisions | accepted limitation; the Decision Ledger may show one entry where there were two, and says so |
| Tier-3 repos | 4 of 8 signals unavailable | renormalise over available signals, label the score partial, never silently compare against tier-1 scores |

That last row matters for the Timeline's impact slider: comparing a partial score to a full one
across a mixed repo would misrank. Scores are only comparable within a tier.

## Calibration

Labelled set: the 200 changes from `0010`'s validation set, each labelled by two reviewers for "did
this set a direction?" on a 0–3 scale.

Procedure: fit `wᵢ` by ordinal regression against the human labels; report Spearman correlation.
Target ρ ≥ 0.6, which is modest on purpose — human agreement on this question is itself imperfect,
and a model claiming to beat inter-rater agreement is overfitting.

Sanity checks that must pass regardless of fit:
- a pure formatting commit scores < 0.1
- a dependency bump scores < 0.1
- a change that introduces a new top-level module scores > 0.5
- a change that swaps a core library scores > 0.5

## Validation

The score drives three features, so it is validated three ways: Spearman against labels, the
sanity checks above, and a qualitative review of what the Timeline's slider surfaces at the 0.6
threshold on four repos we know well. If the slider at 0.6 does not produce a list an engineer
recognises as "the moments that mattered", the score is wrong whatever the correlation says.
