# Blast radius

Status: draft — weights uncalibrated
Last updated: 2026-12-02
Feeds: Impact page (P9), suggested reviewers, review checklist
Depends on: `cochange-coupling.md`, `szz-provenance.md`, E5 dependency graph

## What it measures

Given a seed (file, symbol, module, or a diff), a **ranked list of other artifacts likely to need
attention**, with a per-item reason.

**What it does not measure:** whether a change will break. There is no such prediction available
from history, and claiming one would be dishonest. This is an attention-allocation aid for review,
not a correctness oracle.

## Derivation

Two independent views of "related", fused. They disagree often, and the disagreement is the
interesting part — a file coupled historically but not statically usually indicates an implicit
contract nobody encoded.

### Static term

Reverse reachability over the dependency graph at the current snapshot, decayed per hop:

```
static(n) = d^(hops(seed → n) − 1)          d = 0.6,  hops ∈ [1, 6]
```

Reverse, not forward: the question is "what depends on me", not "what do I depend on". Horizon
capped at 6 because `0.6^6 ≈ 0.047` is below the display threshold anyway — which is also why
`0005` chose recursive CTEs over a graph database.

Edge weight modulates the hop: a single type reference decays faster than 40 call sites.

### Historical term

Directional co-change confidence from `cochange-coupling.md`, recency-decayed:

```
historical(n) = confidence_w(seed → n) · min(1, lift_w(seed, n) / 4)
```

Confidence answers exactly the user's question — given that I edited the seed, how often did `n`
need editing too. Lift is folded in as a capped multiplier so that a strong-but-rare association
cannot outrank a strong-and-common one.

### Fusion

```
risk(n) = w_s·static(n) + w_h·historical(n) + w_f·fix_density(n) − w_t·test_coverage(n)

defaults (uncalibrated):  w_s = 0.35   w_h = 0.40   w_f = 0.15   w_t = 0.10
```

`fix_density` from `szz-provenance.md`: artifacts that historically needed fixing after nearby
changes deserve attention. `test_coverage` subtracts, because well-tested code is where a mistake
gets caught.

Historical is weighted above static on the hypothesis that implicit coupling is both more
surprising and more often missed in review. **That hypothesis is unverified** and is the first thing
the calibration below tests.

### Weights are user-visible and tunable

Four sliders on the Impact page, with a link to this file. Per `math/README.md`, a score nobody can
derive is a score nobody will act on — and teams differ enough that one weight vector will not fit
a monorepo and a microservice fleet equally.

## Assumptions

1. The dependency graph at the current snapshot is representative. Between snapshots it is
   reconstructed and approximate (`0006`).
2. Co-change history predicts future co-change. Weak for rapidly refactoring codebases.
3. Test coverage data is available and accurate. Often neither.
4. The seed is in a tier-1 file, so static edges exist at all (`0012`).

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| New or recently added file | no history, so `historical = 0`, which reads as "safe" | **must** render as *insufficient history*, never as low risk. The single most dangerous failure here |
| Tier-2/3 seed | no static term; score computed from half its inputs | fall back to historical-only and label it, per `0012` |
| Hub module (logger, config, types) | reachable from everything, so it appears in every blast radius | down-weight by inverse node degree; optionally exclude flagged hubs |
| Test files | co-change with their subject by definition | separated into their own "tests to run" output rather than ranked as risk |
| Generated code | spurious coupling | path exclusions from `0012` |
| No coverage data | `w_t` term silently vanishes, inflating all scores | renormalise remaining weights and say coverage is unavailable |
| Monorepo with release-branch batching | co-change inflated across unrelated services | `Change`-level units plus the P95 file-count cut from `cochange-coupling.md` |

## Calibration

Dataset: 6 repos, each with ≥2 years of history. Hold out the last 90 days.

Procedure: for each held-out `Change`, use its first-touched file as the seed and score every other
artifact. Ground truth is the remaining files that `Change` actually touched. Fit `w_*` and `d` by
maximising **precision@10**, with recall@25 reported as a secondary metric.

Baselines to beat, in order:
1. Static reachability alone — if the full model does not beat this, the historical term is
   deleted rather than shipped.
2. Co-change alone.
3. "Files in the same directory", which is embarrassingly strong and the reason this baseline is on
   the list.

Reviewer suggestion is validated separately against actual PR reviewers, which is the more
tractable problem and the more immediately useful output.

## Validation

A score shipped without beating baseline 3 is a number with a confidence interval of "unknown",
and per `math/README.md` that means we show a ranking with no numeric value — or do not ship the
feature. Calibration date and dataset are recorded here on every weight change.
