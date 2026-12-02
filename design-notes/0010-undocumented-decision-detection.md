# 0010 — Undocumented-decision detection

Status: accepted (scoring provisional until labelled)
Date: 2026-12-02
Related: 0001 §2 (`Decision`), math/impact-score.md, math/doc-coverage.md, 0008 (evidence)
Revisit when: precision@20 on the labelled set falls below 0.7, or users consistently dismiss the
top-ranked results
Blocks: the Decision Ledger (P7/P8), which is the product's differentiating feature

---

## Problem

`prior-art/README.md` concedes that most of what GitTime does exists somewhere, often better. Two
columns are genuinely ours, and this is the harder one: **finding decisions that were made, enacted
in code, and never written down.**

The difficulty is that there is no signal for "a decision was made". There is only code that
changed, and the absence of a document explaining it. Absence is a weak signal that is easy to
over-trigger on, and a ledger full of false positives is worse than an empty one — the user stops
opening the page, and the feature dies quietly.

## Definition

An **undocumented decision** is a change cluster that:

1. altered the system's structure in a way that constrains future work, and
2. has no corresponding explanatory artifact — no ADR, no design doc change, no substantive PR
   description, no linked issue stating a rationale.

Both halves matter. A large diff with no docs is often just a large diff. A small diff with no docs
can be a decision — switching a serialisation format is six lines and binds everything downstream.
So the detector keys on **structural consequence**, not on diff size.

## Signals

### Side one: structural impact (`math/impact-score.md`)

Computed per `Change`, each component normalised to [0,1] and combined with calibrated weights:

| Signal | Why it indicates a decision |
|---|---|
| New module boundary created or removed | someone chose a seam |
| Dependency added or removed at module level | a commitment to or away from something |
| Public interface changed (exported signature, API route, schema, event) | binds callers |
| Config or infrastructure change (CI, Dockerfile, runtime version, build tool) | binds the environment |
| Cross-cutting edit — same small change across many files | a convention was adopted |
| Dependency manifest change adding a *new* library | a build-vs-buy decision |
| Directory restructure / mass move | an organising principle changed |
| A revert of a prior decision | a decision to undo, which is itself undocumented twice as often |

Deliberately **not** weighted: lines changed, files changed in isolation, commit count. They
correlate with effort, not with consequence, and they are what makes naive versions of this feature
surface every formatting commit.

### Side two: documentation coverage (`math/doc-coverage.md`)

```
coverage = max(
    1.0  if an ADR or design doc changed in the same Change or within 14 days
         AND references the touched modules,
    0.7  if the PR description contains a rationale (≥2 sentences explaining *why*,
         not a summary of *what*) — classified by a cheap model, not by length,
    0.5  if a linked issue states a problem and the discussion contains a decision,
    0.3  if review comments contain a substantive argument,
    0.0  otherwise
)
```

The PR-description test is the one that needs care. "Refactor auth module" is a title, not a
rationale. "Refactor auth module so the worker and gateway share one validation path, since they
drifted and caused #381" is a rationale. Length is a terrible proxy for this, so it is a
classification task with its own eval set under `AGENT.md` invariant #8.

### Ranking

```
undocumented_score = impact × (1 − coverage)
```

Shown as a sorted ranking. Per `math/README.md`, the numeric value is **not** displayed until it is
calibrated against the labelled set — a sorted list is honest, a precise-looking score we cannot
validate is not.

## Then the LLM, last and narrowly

The detector finds *candidates* arithmetically. Only then does E8's `infer_decision` task run, on
the top candidates, to answer: what appears to have been decided, what alternatives appear in the
review thread, and what the consequences were. Output follows `0008` — the model cites
retrieval-assigned evidence ids, so it cannot invent a commit that supports its story.

The model is never asked "find undocumented decisions". That question invites fabrication, because
a model asked to find something will find something. It is asked "here is a change cluster and its
discussion; describe what was decided, and list what you could not determine."

## Output: a draftable ADR

Each entry offers **Draft ADR**, pre-filled with context, the decision as inferred, the
alternatives found in review, the consequences observed in later commits, and a citation list. The
user edits and exports it as a PR against their own repo.

This is the moment the product stops being an explorer and becomes something a team runs
quarterly — and it is also our honest position on confidence. We do not claim to know what was
decided. We claim to have found the places where something clearly was, and to have assembled the
evidence so a human can write it down in ten minutes instead of two hours.

## Validation

Hand-labelled set: 200 changes across 6 public repos that have real ADR practices, so ground truth
exists on both sides. Two labels per change — "was this a decision?" and "was it documented?" —
from two reviewers with disagreements adjudicated.

| Metric | Target |
|---|---|
| precision@20 on the undocumented ranking | ≥ 0.7 |
| recall of known-undocumented decisions in the top 50 | ≥ 0.5 |
| false-positive rate on formatting / dependency-bump changes | ~0 |
| coverage classifier agreement with human labels | ≥ 0.85 |

Precision is prioritised over recall for the same reason as `0004`: a ledger the user trusts and
which misses things is useful; a ledger full of noise gets closed and never reopened.

We also get a free internal test. `design-notes/` and `memory/decisions-pending.md` make GitTime's
own repository a labelled fixture — every note here is a documented decision, and
`decisions-pending.md` is a list of deliberately undocumented ones. If the detector cannot separate
those two, it does not work.

## Rejected alternatives

- **Ask a model to scan history for undocumented decisions.** Unbounded cost, no reproducibility,
  and it will always produce output whether or not anything is there.
- **Rank by diff size.** Surfaces mass renames and lockfile churn, which is how this feature
  usually fails.
- **Require an ADR directory to exist.** Most repos have none, and those are the ones that need
  this most.
- **Show a numeric score immediately.** Fake precision. A ranking first, a number after calibration.
- **Treat every undocumented change as a finding.** That is the entire git log, which is not a
  feature.
