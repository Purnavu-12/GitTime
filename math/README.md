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

## Planned notes

| File | Covers | Blocks |
|---|---|---|
| `cochange-coupling.md` | support / confidence / lift / PMI, recency decay, the vendored-directory problem | E7, Blast Radius, Map ghost edges |
| `blast-radius.md` | static propagation with hop decay, score fusion, weight calibration | Impact page |
| `symbol-identity.md` | the 5-step matching cascade, similarity thresholds, precision/recall tradeoff | E2, Symbol Biography |
| `hotspot-risk.md` | churn × complexity × fix-density, normalisation across repo sizes | Dashboard |
| `ownership-decay.md` | knowledge decay half-life, bus-factor definition | People page |
| `szz-provenance.md` | blame-based bug attribution, filters, known false-positive sources | E6 |
| `retrieval-ranking.md` | chunking per source kind, RRF fusion, token-budget allocation | E7, E8 |
| `impact-score.md` | what makes a change "architecturally significant" | Timeline impact slider, Decision Ledger ranking |
| `doc-coverage.md` | documentation coverage of a decision; the `impact × (1 − coverage)` ranking | Undocumented detector |

## Rules

- No magic constants in code. A threshold lives here with its justification and is imported from
  one config module.
- A formula change requires updating the calibration date and re-running validation.
- If a score cannot be validated against anything, the UI shows it as a sorted ranking without a
  numeric value. Fake precision is a lie with decimal places.
