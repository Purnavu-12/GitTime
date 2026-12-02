# Co-change coupling

Status: draft — not yet calibrated
Last updated: 2026-12-02
Feeds: E7 scoring, Blast Radius historical term, Architecture Map ghost edges

## What it measures

How often two artifacts (files or symbols) change in the same unit of work, relative to how often
they change at all. This captures **logical coupling** that no static analyser can see: a Go file
and a Markdown doc have no import relationship and may still be tightly bound in practice.

**What it does not measure:** causality, or whether the coupling is desirable. Co-change can mean
"these must change together" (real coupling) or "these happened to be in the same release branch"
(noise). The formula below only separates signal strength, not meaning.

## Derivation

Unit of change is a `Change` (a PR, or a commit cluster where no PR exists) — **not a commit**.
Commit-level co-change badly overcounts repos that squash and undercounts repos that don't, so
normalising on the semantic unit removes a confound that varies by team convention.

Let `N` be the number of changes in the window, `n(a)` the changes touching `a`, and `n(a,b)` the
changes touching both.

```
support(a,b)     = n(a,b) / N
confidence(a→b)  = n(a,b) / n(a)          # asymmetric: a changing implies b changing
lift(a,b)        = [n(a,b)·N] / [n(a)·n(b)]
pmi(a,b)         = log2 lift(a,b)
```

Lift above 1 means they co-change more than independence predicts. Confidence is directional and is
what the Blast Radius page actually needs: given that you are editing `a`, how often did `b` need
editing too.

### Recency decay

Coupling from 2019 should not dominate a 2026 risk estimate. Each change contributes a weight
decaying with age, with half-life `h`:

```
w(c) = 2^(−Δt(c)/h)          Δt in days;  h default 180 days (to be calibrated)

n_w(a)    = Σ_{c ∈ C(a)}    w(c)
n_w(a,b)  = Σ_{c ∈ C(a)∩C(b)} w(c)
N_w       = Σ_{c ∈ C}       w(c)
```

Substituting the weighted counts into the formulas above gives `decayed_weight`, the value stored
on `CoChangeEdge`.

### Significance gate

Lift is wildly unstable at low support: two files that each changed twice and once together get
lift ≈ N/2. We therefore only store and display an edge when

```
n_w(a,b) ≥ 3   AND   lift ≥ 1.5   AND   fisher_exact_p < 0.05
```

Fisher's exact test, not chi-squared, because the contingency tables are small and sparse.

## Assumptions

1. A `Change` is a meaningful unit of intent. Breaks down for repos that batch unrelated work into
   one PR, which is common in some monorepos.
2. Change size is roughly comparable. A 400-file formatting commit couples everything to
   everything.
3. The rename chain from E1 is correct, or `a` before a rename and `a` after it look like two
   artifacts with half the support each.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Bulk formatting / lint commits | false coupling across the whole repo | exclude changes touching > `P95` files; exclude whitespace-only diffs |
| Vendored / generated directories | enormous spurious support | path exclusion config, default-excluding `vendor/`, `dist/`, lockfiles, `*.generated.*` |
| Version-bump commits | couples every manifest | classification `dependency` excluded from coupling |
| Rename not detected | support split in half, edge drops below the gate | depends on E1 similarity threshold; tracked in `symbol-identity.md` |
| Squash-merge repos vs merge-commit repos | different effective change granularity | normalising on `Change` rather than commit; validate on one repo of each style |
| New files | no history, so zero coupling, which reads as "safe" | UI must label this as *insufficient history*, never as low risk |

That last row matters most for the product: the Blast Radius page must distinguish "no coupling
found" from "not enough history to say," because conflating them tells a user a brand-new service
is safe to change.

## Calibration plan

Dataset: 6 repos spanning monorepo/polyrepo and squash/merge conventions, with ≥ 2 years of
history and a known incident log where available.

Procedure: hold out the final 90 days. Fit `h` and the lift gate by maximising precision@10 at
predicting "files that actually changed together in the holdout window," starting from
`h ∈ {90, 180, 365}` days.

Baseline to beat: static import-graph neighbours alone. If decayed co-change does not improve
precision@10 over that baseline, the historical term does not earn its place in the risk score and
we drop it rather than ship a number we cannot defend.
