# Contributing

Read [`AGENT.md`](AGENT.md) first. It carries the architecture, the commands, and fifteen
invariants that are blocking review comments rather than preferences.

## Before you write code

1. **Check `design-notes/`** for a note covering what you are about to change. The
   [index](design-notes/README.md) lists all twelve and explains how they interlock.
2. **If no note covers it and the change is non-trivial, write one first** using
   [`design-notes/_template.md`](design-notes/_template.md). Non-trivial means: a new engine, a
   schema change, a scoring change, a new dependency, anything touching tenancy, keys, or evidence.
3. **Check `memory/state.md`** for what is in flight, so two people do not build the same thing.

## Hard requirements

These come from `AGENT.md` §3 and are not negotiable in review:

- **Every generated claim carries citations** in the `design-notes/0008` format. The model cites
  retrieval-assigned ids; it never writes an identifier.
- **`org_id` and an RLS policy on every new table**, in the same migration, proven by the two-org
  negative test.
- **A user's API key never reaches a log, a URL, a cache key, or a non-allowlisted host.**
- **Every displayed number has a derivation in `math/`.** No magic constants; thresholds live in
  one config module with their justification.
- **Every visualization ships an accessible table twin.** Canvas and WebGL expose nothing to
  assistive technology.
- **No reasoning task without an eval set.** Schema, retrieval recipe, and evals, or the PR is
  incomplete.
- **No dependency with a non-commercial licence.** Add a row to
  [`prior-art/README.md`](prior-art/README.md)'s licence table before adding the dependency.

## New dependencies

Write the `prior-art/` entry first, using [`prior-art/tools/_template.md`](prior-art/tools/_template.md).
It has a required section for *what it does better than us* and *what we reject* — if you cannot
fill both in, the evaluation is not finished. Then add the licence row.

## Commits and branches

```
branch:  {kind}/{slug}        kind ∈ feat | fix | design | chore | refactor
commit:  imperative subject, ≤72 chars, then a body explaining WHY
```

The body matters more here than in most projects. We are building a tool that reconstructs
rationale from commit history, and a repository whose own history is unreadable would be a poor
advertisement. Write the commit message you would want GitTime to find.

Never commit to `main`. Open a PR.

## Pull requests

The description needs a rationale, not a summary of the diff — two sentences explaining why,
referencing the problem or the issue. This is the same standard
[`math/doc-coverage.md`](math/doc-coverage.md) applies when scoring other people's repos, and
failing it on our own would be embarrassing in a measurable way.

Also answer: **does this change invalidate anything in `AGENT.md` or a design note?** If yes, update
it in the same PR.

## Checks

```
make lint          # ruff + eslint + tsc --noEmit + design-lint
make test          # unit + integration, no network
make test:evals    # required if you touched e8_reason
make context-lint  # AGENT.md and design-notes freshness
```

`design-lint` fails on raw hex colours, off-grid spacing, and un-tokenised durations.
`context-lint` fails on a design note stuck in `draft` for 60 days, a note missing from the index,
or `memory/state.md` untouched for 14 days of commits.

## Keeping memory current

At the end of a working session, update [`memory/state.md`](memory/state.md). If a decision was
made in conversation and is not yet in a design note, log it in
[`memory/decisions-pending.md`](memory/decisions-pending.md) — that file is deliberately the same
kind of leak the product detects, and draining it is part of the job.
