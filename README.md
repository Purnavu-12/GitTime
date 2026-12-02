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
hunks, doc lines. A claim without evidence is treated as a bug, not a feature.

> **Status: design phase.** No application code yet. The repository currently holds the design and
> context scaffolding described below.

## Start here

| Document | What it covers |
|---|---|
| [`AGENT.md`](AGENT.md) | conventions, architecture, invariants, commands — read this first |
| [`design-notes/0001`](design-notes/0001-gittime-blueprint.md) | product surface: domain model, 8 analysis engines, 17 pages, phasing, risks |
| [`design-notes/0002`](design-notes/0002-frontend-design-system.md) | UI/UX research across 18 references, design direction, tokens, page specs |
| [`design-notes/0003`](design-notes/0003-multi-tenancy.md) | tenancy, GitHub App identity, the model-API security boundary |
| [`memory/state.md`](memory/state.md) | where the project stands right now |

## Repository layout

```
AGENT.md                  team conventions, architecture, how-to
AGENT.local.example.md    template for personal overrides (AGENT.local.md is gitignored)
IDENTITY.md               agent persona — "The Archaeologist"
USER.example.md           template for personal preferences (USER.md is gitignored)
design-notes/             reasoning recorded before big changes
prior-art/                competitor and library research, incl. licence posture
math/                     derivations and calibration for every score we display
memory/                   running session and task state
.kiro/steering/           loads the above into every agent session automatically
```

This scaffolding is not decoration. For a project whose thesis is that the reasoning behind code
should be recoverable, failing to record our own reasoning would be self-refuting — and the repo
doubles as the first test fixture for GitTime's own undocumented-decision detector.

## Planned stack

Next.js + React 19 + TypeScript + Tailwind v4 (web) · FastAPI + pygit2 + tree-sitter (analysis) ·
Postgres + pgvector with row-level security · Redis + RQ workers · Sigma.js/Graphology and a custom
Canvas2D commit-DAG renderer for visualization.
