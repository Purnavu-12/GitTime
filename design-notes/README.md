# design-notes/

Reasoning recorded **before** a non-trivial change, so the decision is recoverable later.
This directory is also test fixture #1 for GitTime's own Decision Ledger — if our detector cannot
match these notes to the commits that enacted them, the detector is wrong.

## Convention

- Filename: `NNNN-slug.md`, zero-padded, never renumbered, never reused.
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
| [0001](0001-gittime-blueprint.md) | GitTime blueprint | accepted | domain model, 8 engines, 17 pages, phasing, risks |
| [0002](0002-frontend-design-system.md) | Frontend: UI/UX research and design system | accepted | 18-reference survey, OKLCH tokens, app shell, page specs, budgets, a11y, no-key state |
| [0003](0003-multi-tenancy.md) | Multi-tenancy and the blast radius of a leak | accepted | RLS on every table, GitHub App, model-API boundary, deletion |
| [0004](0004-symbol-identity.md) | Symbol identity across time | accepted | matching cascade, precision over recall, lineage edges, fixture suite |
| [0005](0005-graph-storage.md) | Graph storage: Postgres or a graph database | accepted (provisional) | recursive CTEs, the tenancy argument, benchmark gates, igraph escape hatch |
| [0006](0006-snapshot-cadence.md) | Dependency-graph snapshot cadence | accepted | snapshot triggers, reconstruction and its honesty requirement, cost |
| [0007](0007-bring-your-own-api-key.md) | Bring your own API key | accepted | replaces the cost model; key custody, SSRF guard, shared-corpus consent, recalculated abuse |
| [0008](0008-evidence-citation-format.md) | Evidence citation format | accepted | the model cites but never authors; content-addressed locators; computed confidence; cache key |
| [0009](0009-commit-dag-layout.md) | Commit-DAG lane layout | accepted | server-side lanes, binary wire format, filtering without recompute |
| [0010](0010-undocumented-decision-detection.md) | Undocumented-decision detection | accepted (scoring provisional) | the differentiating feature; signals, ranking, ADR drafting, labelled validation |
| [0011](0011-public-first-p0.md) | Public repositories first | accepted | shared public corpus, abuse controls, visibility-drift purge |
| [0012](0012-language-tiers.md) | Language tiers | accepted | TS/JS + Python tier 1, what tiers 2 and 3 mean, exclusions, surfacing the tier |
| [0013](0013-p0-implementation-contract.md) | P0 implementation contract | accepted | table policy classes, anonymous RLS, E1 fact/derived split, purge exception, first vertical slice |

Numbers are assigned on writing and never reused. The design queue is currently empty — everything
on the critical path through the first implementation slice is recorded.

## How they interlock

Read these together, because changing one invalidates assumptions in the others:

- **`0003` + `0011` + `0008`.** `0011` carves a shared public cache out of `0003`'s strict per-org
  isolation. That exception is safe **only** because `0008` forbids an evidence reference from
  crossing a repository or visibility boundary. Both ends are `AGENT.md` invariants (#6 and #11).
- **`0007` amends `0003` and `0011`.** BYOK deletes budget caps, moves provider choice to the user,
  recalculates the abuse model from money to compute, and adds a consent requirement to the shared
  corpus that `0011` did not anticipate.
- **`0004` carries `0002` §6.1.** The hero page is only as good as symbol matching. A biography
  that silently merges two functions is worse than no page, because the user cannot tell.
- **`0012` constrains `0001`, `0010`, and `math/blast-radius.md`.** Tier-3 repos have no symbols,
  so every score computed from structural signals must renormalise and label itself partial.
- **`0005` + `0006` + `0009`.** All three are consequences of one fact: these graphs are too big to
  recompute per request, so everything is snapshotted, cached, and served as windows.

## Next notes, when the work reaches them

Not queued — these are written when the question becomes live, per the convention above.

| Likely # | Trigger |
|---|---|
| 0013 | first private-repo customer → GitHub App installation flow |
| 0014 | eras and narrative generation (P4) |
| 0015 | a second tracker (GitLab or Jira) |
| 0016 | managed inference tier, if we ever sell one — this is where the deleted cost model returns |
