# design-notes/

Reasoning recorded **before** a non-trivial change, so the decision is recoverable later.
This directory is also test fixture #1 for GitTime's own Decision Ledger — if our detector cannot
match these notes to the commits that enacted them, the detector is wrong.

## Convention

- Filename: `NNNN-slug.md`, zero-padded, never renumbered.
- Use `_template.md`. Every note needs `Status`, `Date`, `Related`, and **`Revisit when`**.
- A note is written *before* the work, and updated with what actually happened *after*.
- Superseding, not deleting: set `Status: superseded by NNNN` and leave the note in place. The
  wrong turns are the valuable part.
- Anything that overflows `AGENT.md` lands here.

`Status` values: `draft` → `accepted` → `superseded by NNNN` | `rejected` | `implemented`.
`make context-lint` fails if a note sits in `draft` for more than 60 days or is missing from this
index.

## Index

| # | Title | Status | Covers |
|---|---|---|---|
| [0001](0001-gittime-blueprint.md) | GitTime Blueprint: product surface, architecture, context template | accepted | domain model, 8 engines, 17 pages, phasing, risks |
| [0002](0002-frontend-design-system.md) | Frontend: UI/UX research, design direction, design system | accepted | 18-reference survey, tokens, app shell, page specs, budgets, a11y |
| [0003](0003-multi-tenancy.md) | Multi-tenancy, identity, and the blast radius of a leak | accepted | RLS, GitHub App, model-API boundary, deletion |
| [0004](0004-symbol-identity.md) | Symbol identity across time | accepted | matching cascade, precision-over-recall, lineage edges, fixture suite |
| [0008](0008-evidence-citation-format.md) | Evidence citation format | accepted | the wire format; why the model can't forge a SHA; computed confidence; cache key |
| [0011](0011-public-first-p0.md) | Public repositories first: P0 scope and its consequences | accepted | shared public corpus, abuse controls, visibility drift purge |

Numbers are assigned on writing and never reused, so gaps below are notes still queued.

## Queued

| # | Title | Why it's needed |
|---|---|---|
| 0005 | Graph storage: Postgres recursive CTEs vs a graph DB | deferred in 0001; needs a benchmark before P2 |
| 0006 | Dependency-graph snapshot cadence | cost/resolution tradeoff; wrong answer makes ingestion unaffordable |
| 0007 | LLM cost model and budget enforcement | the quotas in 0011 are guesses until a 50k-commit ingest is measured |
| 0009 | Commit-DAG lane layout algorithm | server-side layout for 100k+ commits at 60fps |
| 0010 | Undocumented-decision scoring and calibration | the differentiating feature; needs a labelled dataset |
| 0012 | Language tiers and tree-sitter query sets | records the TS/JS + Python tier-1 decision and what tier-2/3 actually mean |

## Reading order for the three accepted notes added today

`0011` carves a shared-cache exception out of `0003`'s per-org isolation, and that exception is
only safe because of `0008`'s same-repo, same-visibility invariant. `0004` is what the hero page
in `0002` §6.1 stands on. They interlock — do not change one without re-reading the others.
