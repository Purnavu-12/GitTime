# GitTime

**A time machine for code.** Instead of understanding software only by reading its current state,
GitTime reconstructs the history behind it — and the reasoning that produced it.

It fuses git archaeology, code structure analysis, issue and PR threads, documentation, and LLM
reasoning to answer the questions a codebase cannot answer about itself:

- Why was this function created?
- What problem did this commit solve?
- What changed after this architecture decision?
- Which files are likely affected if I modify this service?
- **Which decisions were made but never documented?**

Every answer carries citations to primary evidence — commit SHAs, PR numbers, issue numbers, diff
hunks, doc lines. A claim without evidence is treated as a bug, not a feature, and the reasoning
layer is built so that fabricating a commit reference is structurally impossible rather than
merely discouraged.

> **Status: P0 foundation implemented.** The first vertical slice accepts a public GitHub URL,
> creates a resumable E1 ingestion job, persists git facts behind row-level security, and exposes
> an accessible commit timeline. Selecting a commit quotes its message under an evidence id and
> lists the files the diff touched. Symbol analysis and AI reasoning are deliberately next, not
> simulated.

## How it works

The current slice takes a public GitHub URL and reconstructs the durable git record without a model
key: commits, parent edges, refs, author identities, renames, and file changes. Records become
browsable in the timeline after each durable batch instead of waiting for a full ingest.

The later reasoning slice asks for the user's own model API key. There is no billing — inference
runs on that key. Git- and structure-derived features continue to work with no key; only generated
prose requires one.

## Run it locally

Requirements: Python 3.12, Node 22, uv, npm, and Docker Compose.

```bash
cp .env.example .env
make install
make infra-up
make migrate
```

Then run these in separate terminals:

```bash
make api
make worker
make scheduler
make web
```

Open `http://localhost:3000`. For an E1 smoke run that does not need Postgres or Redis:

```bash
make ingest REPO=https://github.com/owner/repository
```

Before a pull request:

```bash
make lint
make test
make build
make context-lint
```

The development sandbox used to author this slice had no working container runtime, so local
validation rendered the migration in Alembic offline mode. CI starts PostgreSQL, migrates up,
checks forced RLS, role grants and cross-tenant foreign keys, migrates down, then migrates up again.

## Start here

| Document | What it covers |
|---|---|
| [`AGENT.md`](AGENT.md) | conventions, architecture, commands, and fifteen invariants — read this first |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | how to make a change here |
| [`design-notes/`](design-notes/README.md) | thirteen notes, indexed, with a map of how they interlock |
| [`math/`](math/README.md) | a derivation for every number the product displays |
| [`prior-art/`](prior-art/README.md) | competitive matrix, dependency licences, research to read |
| [`memory/state.md`](memory/state.md) | where the project stands right now |

### The design record

| # | Note | |
|---|---|---|
| [0001](design-notes/0001-gittime-blueprint.md) | Blueprint | domain model, 8 engines, 17 pages, phasing |
| [0002](design-notes/0002-frontend-design-system.md) | Frontend design system | 18-reference UI/UX survey, tokens, page specs |
| [0003](design-notes/0003-multi-tenancy.md) | Multi-tenancy | RLS, identity, the model-API boundary |
| [0004](design-notes/0004-symbol-identity.md) | Symbol identity across time | the engine the hero page stands on |
| [0005](design-notes/0005-graph-storage.md) | Graph storage | Postgres over a graph DB, decided on tenancy |
| [0006](design-notes/0006-snapshot-cadence.md) | Snapshot cadence | why not a graph per commit |
| [0007](design-notes/0007-bring-your-own-api-key.md) | Bring your own API key | key custody; replaces the cost model |
| [0008](design-notes/0008-evidence-citation-format.md) | Evidence citation format | why a fabricated SHA is impossible |
| [0009](design-notes/0009-commit-dag-layout.md) | Commit-DAG lane layout | 100k commits at 60fps |
| [0010](design-notes/0010-undocumented-decision-detection.md) | Undocumented-decision detection | the differentiating feature |
| [0011](design-notes/0011-public-first-p0.md) | Public repositories first | P0 scope and the shared corpus |
| [0012](design-notes/0012-language-tiers.md) | Language tiers | TS/JS + Python tier 1, and honest degradation |
| [0013](design-notes/0013-p0-implementation-contract.md) | P0 implementation contract | policy classes, anonymous RLS, the first vertical slice |

## Repository layout

```
AGENT.md                  team conventions, architecture, invariants, how-to
apps/web/                 Next.js product surface and accessible timeline
apps/api/                 FastAPI intake, progress, and history read API
engines/e1_git/           deterministic pygit2 fact extraction
engines/e2_symbols/       tree-sitter symbols + precision-first identity matching
packages/core/            shared settings, schema contracts, and SQLAlchemy model
services/worker/          resumable RQ ingestion and visibility lifecycle
infra/migrations/         frozen schema and row-level security policies
scripts/                   context and design-system lint
AGENT.local.example.md    template for personal overrides (AGENT.local.md is gitignored)
IDENTITY.md               agent persona — "The Archaeologist"
USER.example.md           template for personal preferences (USER.md is gitignored)
CONTRIBUTING.md           how to make a change here
design-notes/             reasoning recorded before big changes
prior-art/                tools/ libraries/ papers/ — research and licence posture
math/                     derivations and calibration for every displayed score
memory/                   running session and task state
.kiro/steering/           loads the above into every agent session automatically
```

This scaffolding is not decoration. For a project whose thesis is that the reasoning behind code
should be recoverable, failing to record our own reasoning would be self-refuting — and the repo
doubles as the first test fixture for GitTime's own undocumented-decision detector:
`design-notes/` is a set of documented decisions, `memory/decisions-pending.md` is a list of
undocumented ones, and a detector that cannot separate the two does not work.

## Planned stack

Next.js + React 19 + TypeScript + Tailwind v4 (web) · FastAPI + pygit2 + tree-sitter (analysis) ·
Postgres + pgvector with row-level security · Redis + RQ workers · Sigma.js/Graphology for the
architecture map and a custom Canvas2D renderer for the commit DAG.

## Licence

Not yet chosen. Until one is added, all rights are reserved.
