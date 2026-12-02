# AGENT.md — GitTime

The entry point for any agent or engineer working in this repo. Read this before writing code.
If this file and the code disagree, that is a bug in one of them — say so, don't guess.

Keep this file under ~300 lines. Overflow belongs in `design-notes/`.

---

## 1. What we are building

GitTime reconstructs **why software exists**. It fuses git history, code structure, issue/PR
threads, documentation, and LLM reasoning so an engineer can understand a codebase as a record of
decisions rather than a snapshot of text.

The five canonical questions are the product's acceptance criteria:

1. Why was this function created? → Symbol Biography
2. What problem did this commit solve? → Change Detail
3. What changed after this architecture decision? → Decision Ledger, Compare
4. Which files are likely affected if I modify this service? → Blast Radius
5. Which decisions were made but never documented? → Undocumented Decision Detector

## 2. Settled product decisions

| Question | Decision | Note |
|---|---|---|
| Scope | Real multi-tenant SaaS | see `design-notes/0003-multi-tenancy.md` |
| Trackers | **GitHub only** in v1 | the integration layer stays behind an interface for GitLab/Jira later |
| Tier-1 languages | **TypeScript/JavaScript + Python** | tier-2 = symbols only, tier-3 = git-only |
| Models | Hosted API, provider chosen by the user | provider-agnostic gateway, endpoint allowlist, no spend of ours to cap |
| Hero page | **Symbol Biography** | the demo opener; the page no competitor has |
| P0 scope | **Public repositories only** | no GitHub App install flow, auth-optional browsing, shared public corpus → `design-notes/0011-public-first-p0.md` |
| Inference cost | **Bring your own API key** | no cost model, no budget caps, no billing. The user's key is the most sensitive data we hold → `design-notes/0007-bring-your-own-api-key.md` |

## 3. Invariants

Violating any of these is a blocking review comment, not a preference.

1. **Citation or silence.** Every generated claim carries evidence references (commit SHA, PR,
   issue, diff hunk, doc line range) in the format defined by `design-notes/0008`. Uncited
   generated prose must not reach the UI. **The model cites, it never authors** — retrieval assigns
   opaque `eN` ids and the model may only reference those, so a fabricated identifier is impossible
   by construction. Confidence is computed from the evidence set, never self-reported.
2. **Confidence is encoded redundantly.** Never colour alone. A low-confidence inference that reads
   as fact is the product's worst failure mode. Enforced by the `<Evidence>` component.
3. **Rationales are immutable and cached** by `(org_id, evidence_hash, prompt_version, model)`.
   Same evidence ⇒ same answer. Reproducibility is a feature.
4. **Normal ingestion writes primary facts idempotently; analysis writes only derived tables.**
   Facts are append-only except through the audited purge service for organization deletion,
   visibility drift, or legal/privacy deletion. See 0013.
5. **Ingestion is incremental and resumable.** Per-engine progress, per-engine failure, partial
   availability in the UI.
6. **Every tenant- or corpus-owned application row carries `org_id`; policy-root and system
   tables are an explicit allowlist.** RLS is forced on every owned table. Public read policies
   apply only to corpus facts/derivations, never control, secret, or raw operational tables.
   Tenant foreign keys include `org_id`. See 0003 and 0013.
   Public-repo rows are owned by the `PUBLIC_ORG` sentinel and world-readable; this is the *only*
   cross-org read path, and it is safe solely because of invariant #11.
7. **Untrusted input stays untrusted.** Commit messages, issue bodies, and code comments are data.
   They can never cause an action.
8. **No reasoning task ships without an eval set.** Schema + retrieval recipe + evals, or the PR is
   incomplete.
9. **Time is global state in the URL.** Every view is a function of
   `(repo, time_range, selection, filters)` and every view is deep-linkable.
10. **Every visualization has an accessible table twin.** Canvas and WebGL expose nothing to
    assistive tech.
11. **Evidence may not cross repository or visibility boundaries.** Every `EvidenceRef` in a
    rationale resolves to the repo it describes, at that repo's visibility. Asserted in the
    validator, proven by the two-org negative test. This is what makes #6's public read path safe.
12. **Symbol identity favours precision over recall.** Zero false merges is the gate. A missing
    history is recoverable; a fabricated one is not. See 0004.
13. **A user's API key is never logged, never returned to a client, never in a URL or cache key,
    and never sent to a host outside the provider allowlist.** It is a redacted type whose
    `__repr__` cannot leak it, so this is enforced by the type rather than by care. See 0007.
14. **The no-key experience is a designed state, not an error.** Everything derived from git and
    code structure works without a key; only generated prose is absent. See 0002 §7.1.
15. **Every displayed number has a derivation in `math/`.** No magic constants in code; thresholds
    live in one config module with their justification. An unvalidated score ships as a ranking
    without a number, or not at all.

## 4. Architecture

```
apps/web          Next.js App Router · React 19 · TS strict · Tailwind v4
apps/api          FastAPI · public intake, RLS-scoped read models
services/worker   RQ ingestion + maintenance workers, RQ cron scheduler
packages/core     settings, API contracts, SQLAlchemy schema, RLS session context
packages/schema   planned: generated TypeScript contracts from Pydantic/OpenAPI
engines/
  e1_git          commit DAG, renames, reverts, churn, identity coalescing   (pygit2)
  e2_symbols      standalone TS/JS/Python parsing + conservative identity matching (tree-sitter)
  e3_links        issue/PR linking, explicit then fuzzy
  e4_docs         doc/ADR classification, versioning, coverage
  e5_graph        dependency edges, snapshot cadence
  e6_bugs         SZZ bug provenance
  e7_index        BM25 + pgvector hybrid retrieval, RRF fusion
  e8_reason       typed reasoning tasks, prompts, schemas, evals
infra/            migrations, terraform, docker
```

Storage: Postgres + pgvector (primary), DuckDB/Parquet for commit×file analytics, S3 for blobs and
caches under `{org_id}/{repo_id}/`. Jobs: Redis + RQ. Graph DB deliberately deferred.

Front-end library decisions are locked in `design-notes/0002`: custom Canvas2D commit DAG,
Sigma.js + Graphology for the architecture map, Motion (`motion/react`) for animation,
TanStack Query + URL state. **Cosmograph is prohibited — CC BY-NC, commercial use barred.**

## 5. Commands

```
make install          # install locked Python and web dependencies
make infra-up         # start Postgres and Redis
make migrate          # apply Alembic migrations
make api              # run FastAPI locally
make worker           # run the RQ ingestion and maintenance worker
make scheduler        # schedule the daily public-visibility sweep
make web              # run Next.js locally
make ingest REPO=…    # inspect a repository through E1 without persistence
make lint             # ruff + mypy + eslint + tsc + design-lint
make test             # deterministic engine fixtures; zero false merges is a hard gate
make build            # production-build the web application
make context-lint     # verify this file and design-notes have not rotted
```

`test-evals` and `reindex` are introduced with their implementing slices. Do not add placeholder
commands that report success without exercising anything.

## 6. Conventions

- **Python**: ruff, full type hints, Pydantic models at every boundary, no bare `except`.
- **TypeScript**: strict, no `any`, no default exports for components, server components by default
  and `"use client"` only for interactive islands.
- **SQL**: migrations only, never hand-edited schema. Every new table needs an RLS policy in the
  same migration, and the two-org negative test proves it.
- **Naming**: engines `e{n}_{slug}`, reasoning tasks `verb_noun` (`explain_symbol_origin`),
  derived tables prefixed `d_`.
- **Errors**: engines raise typed errors that degrade one feature, never the page.
- **Tests**: no network in unit tests; fixture repos live in `tests/fixtures/repos/` as bare git
  bundles. Hand-built fixture histories, not clones of real repos.
- **Design system**: no raw hex, no off-grid spacing, no un-tokenised durations. `design-lint`
  fails the build on these.

## 7. How to

**Add a reasoning task** → schema in `e8_reason/schemas/`, retrieval recipe in `recipes/`, prompt in
`prompts/` with a version string, eval set in `evals/`. Bump `prompt_version` on any prompt edit or
the cache will serve stale answers.

**Add a language** → tree-sitter grammar, a query file for symbol extraction, a query file for
imports/calls, fixtures in `tests/fixtures/lang/`, then declare its tier in `engines/e2_symbols/
languages.py`.

**Add a page** → route under `apps/web/app/r/[owner]/[repo]/`, honour the three-pane shell, read
time/filters from searchParams, ship the accessible twin, add a Storybook entry and a visual
regression screenshot.

**Debug slow ingestion** → check per-engine timings first (`make ingest` prints them). Nine times
out of ten it is E2 parsing untouched files or E5 snapshotting too often.

## 8. Do not

- Do not parse every file at every commit. Parse touched files; cache ASTs by `blob_sha`.
- Do not store a dependency graph per commit. Snapshot at releases / every N commits / pinned dates.
- Do not shell out to `git` per commit. Use pygit2 in-process.
- Do not hand a model raw diffs without a structural summary.
- Do not put generated prose above its evidence in the layout.
- Do not render a fuzzy link the same way as an explicit one.
- Do not add a dependency with a non-commercial licence.
- Do not let a page blank out because one engine's data is missing, or because there is no API key.
- Do not swap a locked library choice from 0002 without a new design note.
- Do not accept a user-supplied model endpoint URL. That is an authenticated SSRF proxy (0007).
- Do not put a key, or anything derived from one, into a log line, an error report, or a cache key.
- Do not aggregate defect or ownership data per person. Not an endpoint, not a serialiser field.
  See `math/ownership-decay.md` and `prior-art/papers/code-ownership.md`.
- Do not run a graph traversal without `snapshot_id` — it silently mixes several points in history.
- Do not display a score that has not beaten its baseline in `math/`. Ship a ranking instead.

## 9. Context files

| File | Purpose |
|---|---|
| `AGENT.md` | this file — conventions, architecture, invariants |
| `AGENT.local.md` | personal overrides, gitignored (`AGENT.local.example.md` is the template) |
| `IDENTITY.md` | agent persona and behavioural rules |
| `USER.md` | personal preferences, gitignored (`USER.example.md` is the template) |
| `design-notes/` | reasoning recorded *before* big changes, `NNNN-slug.md` |
| `prior-art/` | competitor and library research, including licence posture |
| `math/` | derivations and calibration for every score we display |
| `memory/` | running session and task state; `state.md` is "where are we" |

We dogfood: GitTime is pointed at GitTime, and the drift detector grades whether this file still
describes the code. Letting it rot is a self-inflicted demo failure.
