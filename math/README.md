# math/

Derivations, calibration, and failure modes for every number GitTime displays.

**Why this directory is mandatory.** The Blast Radius page asks engineers to trust a risk score
before they touch production code. A score nobody can derive is a score nobody will act on, and a
score that is wrong in an unexamined way is worse than no score. Every formula shown in the UI
links here.

## Required sections per note

1. **What it measures** in one sentence, plus what it explicitly does not measure.
2. **Derivation** — the formula, with every symbol defined.
3. **Assumptions** — stated plainly, because these are where the score breaks.
4. **Failure modes** — concrete cases that produce a wrong answer, and how the UI should hedge.
5. **Calibration** — the dataset, the procedure, the resulting parameters, and the date.
6. **Validation** — how we know it is better than the obvious baseline.

## Notes

All written. Every one is `draft` until its calibration section has a date and a result —
**no formula here has been calibrated yet**, because calibration needs ingested repos.

| File | Covers | Blocks |
|---|---|---|
| [`cochange-coupling.md`](cochange-coupling.md) | support / confidence / lift / PMI, recency decay, the vendored-directory problem | E7, Blast Radius, Map ghost edges |
| [`blast-radius.md`](blast-radius.md) | hop-decayed reverse reachability, score fusion, user-tunable weights | Impact page |
| [`symbol-identity.md`](symbol-identity.md) | cascade thresholds, the name-swap case, the 12-token floor | E2, Symbol Biography |
| [`impact-score.md`](impact-score.md) | what makes a change architecturally significant; what is deliberately zero-weighted | Timeline slider, snapshot triggers, Decision Ledger |
| [`doc-coverage.md`](doc-coverage.md) | the rationale classifier, the 14-day ADR window, the external-wiki blind spot | Undocumented detector |
| [`szz-provenance.md`](szz-provenance.md) | blame-based attribution, the pure-addition failure, the no-per-person rule | E6, fix density |
| [`hotspot-risk.md`](hotspot-risk.md) | multiplicative churn × complexity, percentile normalisation | Dashboard, File Detail |
| [`ownership-decay.md`](ownership-decay.md) | knowledge half-life, bus factor, loss risk, the structural misuse guard | People page, reviewers |
| [`retrieval-ranking.md`](retrieval-ranking.md) | chunking per source kind, RRF fusion, token budget, BM25-only degradation | E7, E8 |

## Cross-cutting conventions these notes share

- **180-day half-life** for change-recency decay (`cochange-coupling.md`, `hotspot-risk.md`) and
  **365-day** for knowledge decay (`ownership-decay.md`). Both are guesses. If one moves in
  calibration, check whether the other should move with it.
- **Percentile normalisation within a repo**, never absolute values across repos or languages.
- **Partial inputs must be labelled.** A score computed from half its signals — a tier-3 file with
  no dependency graph, a repo with no coverage data — renormalises over what is available and says
  so. Silent renormalisation is how a confident wrong number gets shipped.
- **"No data" is never rendered as "low risk."** A brand-new file has no co-change history; that
  is insufficient evidence, not safety. This is the most dangerous failure mode shared across
  `blast-radius.md`, `hotspot-risk.md`, and `ownership-decay.md`.

## Rules

- No magic constants in code. A threshold lives here with its justification and is imported from
  one config module.
- A formula change requires updating the calibration date and re-running validation.
- If a score cannot be validated against anything, the UI shows it as a sorted ranking without a
  numeric value. Fake precision is a lie with decimal places.
