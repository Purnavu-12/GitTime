# Documentation coverage

Status: draft — classifier not yet built
Last updated: 2026-12-02
Feeds: Decision Ledger ranking (`0010`), Change Detail's "no documentation changed" banner, the
Agent Workbench drift detector

## What it measures

Whether a `Change` is accompanied by an artifact that explains **why** it was made.

**What it does not measure:** documentation quality, or whether the explanation is correct. A
confidently wrong ADR scores 1.0. We are detecting the presence of recorded reasoning, not auditing
it.

## Derivation

A maximum over tiers of evidence, because the strongest available artifact determines coverage:

```
coverage = max(
  1.0   an ADR or design doc changed in the same Change, or within 14 days,
        AND references at least one touched module
  0.7   the PR description contains a rationale
  0.5   a linked issue states a problem AND the thread contains a decision
  0.3   review comments contain a substantive argument about approach
  0.0   none of the above
)
```

The 14-day window exists because teams write the ADR after the implementation lands at least as
often as before. Requiring same-`Change` coupling would mark well-documented decisions as
undocumented. The module-reference requirement stops an unrelated ADR landing in the same window
from granting false credit.

### The rationale classifier

This is the hard part and it is a classification task, not a heuristic.

> "Refactor auth module" — a title.
> "Refactor auth module so the gateway and worker share one validation path; they drifted and
> caused #381." — a rationale.

Length is a terrible proxy: a one-sentence rationale beats four paragraphs of changelog. So a cheap
model classifies the PR body into `{rationale, summary, template-only, empty}` with its own eval
set, per `AGENT.md` invariant #8. Template-only bodies — an unfilled PR template, which is extremely
common — must classify as `empty`, and detecting them needs the repo's own template as a reference.

Signals the classifier should weigh: causal language ("because", "so that", "in order to"),
reference to a problem state, mention of a rejected alternative, and a link to an issue that itself
states a problem. Signals it should ignore: bullet counts, body length, emoji, checklists.

## Assumptions

1. ADRs are findable. Detection covers `docs/adr/`, `doc/adr/`, `architecture/decisions/`,
   `adr/`, plus any Markdown file matching `^\d{3,4}[-_]` or containing an ADR-shaped heading set
   (Context / Decision / Consequences).
2. Issue links are resolvable. Explicit links are reliable; fuzzy links from E3 are **excluded from
   coverage scoring entirely** — granting documentation credit on a guessed link would invent
   documentation.
3. The PR body is the author's explanation. Untrue for squash-merge workflows where the body is
   auto-generated from commit subjects; those should classify as `summary`.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Unfilled PR template | reads as a long, substantive body | classifier must treat template boilerplate as empty; compare against the repo's template file |
| Auto-generated squash bodies | commit subjects look like a summary | classified as `summary` (0.0), which is correct |
| Repo with no ADR practice at all | every change scores ≤0.7, so the ledger floods | ranking is relative within a repo, so the flood self-corrects; also `0010` ranks by `impact × (1 − coverage)` so low impact still filters |
| Decision documented in an external wiki | invisible to us, scores 0.0, generates a false positive | stated limitation; a future integration could fix it. The ledger's dismiss action teaches us which repos this affects |
| Documentation in code comments | genuine rationale we would miss | comment-diff rationale as a future 0.4 tier; not in P0 |
| ADR written months later | outside the 14-day window | the Decision Ledger links the ADR when it eventually appears, and the entry resolves itself |
| Non-English documentation | classifier degradation | measure before claiming support; do not silently score 0.0 |

The external-wiki case is the most important one to be honest about. A team whose decisions live in
Confluence will see a ledger full of false positives, and the page's credibility depends on saying
"we only see what is in the repository" rather than implying nothing was written down.

## Calibration

Dataset: the 200-change labelled set from `0010`, with a second label per change — "is the
reasoning for this recorded anywhere in the repo?" — plus a pointer to where.

Targets:
- classifier agreement with human labels ≥ 0.85
- zero cases where an unfilled template scores above 0.0
- the tier assignment (1.0 / 0.7 / 0.5 / 0.3) correlates with reviewers' ranking of "how well
  explained is this?" at ρ ≥ 0.6

## Validation

GitTime's own repository is the free fixture. `design-notes/` is a set of changes that should score
1.0; `memory/decisions-pending.md` enumerates decisions deliberately *not* yet written up, which
should score low. If coverage cannot separate those two sets, it does not work — and since
`0010`'s whole feature multiplies by `(1 − coverage)`, a broken coverage score breaks the
differentiating feature rather than just degrading it.
