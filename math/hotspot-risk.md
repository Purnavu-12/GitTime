# Hotspot risk

Status: draft — weights uncalibrated
Last updated: 2026-12-02
Feeds: Repo Dashboard top-10, File Detail, Symbol Biography stability score
Reference: `prior-art/tools/codescene.md` (they do this better than us today)

## What it measures

Which parts of a codebase combine **high change frequency** with **high complexity** — the places
where effort concentrates and mistakes are most likely to land.

**What it does not measure:** code quality. A hotspot can be a well-written module that happens to
sit where the product is actively evolving. The UI must frame hotspots as *where attention goes*,
not as *what is bad*, or the page becomes an accusation.

## Derivation

```
risk(f) = churn_norm(f)^α · complexity_norm(f)^β · (1 + γ·fix_density(f))

defaults: α = 1.0, β = 1.0, γ = 0.5
```

Multiplicative, not additive, and that is the key modelling choice: a file that changes constantly
but is trivially simple is not a hotspot, and neither is a gnarly file nobody touches. Risk needs
both, so either factor near zero should zero the product. An additive model would rank a 5,000-line
untouched legacy file alongside a genuinely volatile one.

### Churn, recency-weighted

```
churn(f) = Σ_{c ∈ changes(f)} 2^(−Δt(c)/h) · lines_changed(c)^0.5      h = 180 days
```

Square root on line count because the tenth line changed in a commit tells you much less than the
first. Same 180-day half-life as `cochange-coupling.md`, for consistency rather than because it is
independently derived — if that calibration moves, this one moves with it.

### Complexity

Cyclomatic complexity summed over symbols for tier-1 files. For tier-2 and tier-3, fall back to a
proxy: `log(lines) × mean_indentation_depth`. Indentation depth is a crude and surprisingly
effective complexity proxy, and it works without a parser, which is what tier-3 needs.

The fallback must be labelled, because the two measures are not comparable. Mixing them in one
ranking across a polyglot repo would misrank, so rankings are computed per tier and merged by
percentile rather than by raw value.

### Normalisation

Percentile rank within the repo, not absolute values. Absolute complexity numbers mean nothing
across languages — idiomatic Python and idiomatic Java have different baselines — and users care
about "the worst parts of *this* codebase".

## Assumptions

1. Change frequency reflects active development rather than instability. Mostly true; false for
   files that change because they are fragile, which is the interesting case and indistinguishable
   from the outside.
2. Cyclomatic complexity correlates with difficulty. Weakly supported in the literature and still
   the best cheap measure available.
3. Exclusions are correct. Generated and vendored code will otherwise dominate completely.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Generated files | enormous churn, meaningless | `0012` exclusions; this is the single biggest source of garbage hotspots |
| Lockfiles, snapshots, fixtures | high churn, zero complexity | multiplicative model already suppresses them; also excluded by path |
| Large switch/dispatch tables | high complexity, low real difficulty | accepted; cyclomatic complexity's known weakness |
| Monorepo scale differences | one service's normal is another's extreme | percentile ranks computed per top-level package when the repo is detected as a monorepo |
| Recently rewritten file | churn spike reads as instability | recency weighting causes this by design; the File Detail trend chart shows the spike in context |
| Test files | churn tracks their subject | ranked separately, not mixed into the main list |
| A file that is simply the product's centre of gravity | tops the list forever, uninformatively | show *rate of change* in rank alongside absolute rank, so movement is visible |

## Calibration

Dataset: 4 repos with accessible incident or bug-label history, so hotspot rank can be compared
against where defects actually landed.

Procedure: fit `α`, `β`, `γ` to maximise rank correlation between hotspot rank and
bug-fix-count rank over the following 180 days. Report Spearman ρ.

Baseline to beat: **churn alone**. CodeScene's published work suggests the churn × complexity
combination beats either factor alone, and if we cannot reproduce that on our own data we should
ship churn alone rather than a more complicated score with no demonstrated benefit.

## Validation

Hotspots are the least novel thing we compute and the most likely to be compared against a mature
competitor, so the honest position is in `prior-art/README.md`: CodeScene does this better today.
Our value is not a better hotspot number — it is that clicking a hotspot leads to the biography,
the decisions, and the reasoning behind why that file is the way it is. The score only needs to be
defensible, not best in class.
