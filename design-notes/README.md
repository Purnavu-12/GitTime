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

## Queued

| # | Title | Why it's needed |
|---|---|---|
| 0004 | Symbol identity across time | riskiest engine; the 5-step matching cascade needs calibration and a precision/recall target |
| 0005 | Graph storage: Postgres recursive CTEs vs a graph DB | deferred in 0001; needs a benchmark before P2 |
| 0006 | Dependency-graph snapshot cadence | cost/resolution tradeoff; wrong answer makes ingestion unaffordable |
| 0007 | LLM cost model and budget enforcement | per-org caps need real numbers from a 50k-commit ingest |
| 0008 | Evidence citation format | the wire format for `Rationale.evidence[]`; blocks both E8 and the frontend `<Evidence>` component |
| 0009 | Commit-DAG lane layout algorithm | server-side layout for 100k+ commits at 60fps |
| 0010 | Undocumented-decision scoring and calibration | the differentiating feature; needs a labelled dataset |
