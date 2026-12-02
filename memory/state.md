# Project state

Last updated: 2026-12-02
Phase: **pre-P0 — documentation complete, no code written**

## Where we are

Twelve design notes, nine math derivations, ten prior-art entries, and the full context scaffold.
No application code, no migrations, no CI.

The design queue is empty: every question on the critical path through P3 (Decision Ledger) is
recorded, and `memory/decisions-pending.md` has been drained. The next design notes get written
when their question becomes live, not in advance.

## Settled

| | |
|---|---|
| Product | multi-tenant SaaS; RLS and `org_id` from the first migration |
| P0 scope | **public GitHub repositories only**; no install flow, auth-optional browsing |
| Inference | **bring your own API key** — no cost model, no budget caps, no billing |
| Trackers | GitHub only in v1, behind an interface |
| Languages | tier-1 TypeScript/JavaScript + Python; tier-3 (git-only) is a supported state, not a failure |
| Hero page | Symbol Biography |
| Frontend | Next.js + Tailwind v4 OKLCH + shadcn; Sigma.js for the map, custom Canvas2D for the DAG; Cosmograph rejected on licence |
| Storage | Postgres + pgvector, recursive CTEs, no graph DB — decided on tenancy grounds |
| Evidence | the model cites retrieval-assigned ids and never authors one; confidence is computed |
| Identity | symbol matching optimises precision; zero false merges is the gate |

## What is deliberately unbuilt

GitHub App installation, secret scrubbing (written but inert until private repos), seats and
billing, webhook sync, eras and narrative generation, any tracker but GitHub, managed inference.

## Blockers

None technical. Three judgement calls are listed in `decisions-pending.md` under *Open*, and only
one of them gates work: which repos form the showcase allowlist, since under BYOK they are the only
way a visitor can evaluate the product before handing over a key.

## Next actions

1. **Scaffold the monorepo** per `AGENT.md` §4. First migration carries `org_id` + RLS on every
   table, the `PUBLIC_ORG` sentinel, and the two-org negative test.
2. **Build E1** (git archaeologist, pygit2) and ingest a 50k-commit public repo. Record per-engine
   timings — they decide whether the `0007` caps are right and whether `0006`'s 250-commit snapshot
   cadence is affordable.
3. **Build the `0004` fixture repository** — 30 known refactorings — *before* E2. Start with the
   name-swap case, which is the one that breaks naive implementations.
4. **Build E2** against it. Gate: zero false merges.
5. **Benchmark `0005`** before any P2 work: 6-hop reverse reachability under 500ms p95, with the
   reverse index in place.
6. Only then start the Symbol Biography UI.

Calibration work (every `math/` note is uncalibrated) unblocks itself once step 2 gives us ingested
repos. None of those formulas should be displayed as a number before then — rankings only.

## Notes for whoever picks this up

Build order is riskiest-first on purpose. The temptation is to build the hero page early because it
demos well, but it is only as good as E2's matching, and a biography that silently merges two
unrelated functions is worse than no page — the user cannot tell it is wrong.

Two commitments that are easy to defer and should not be: the daily visibility sweep (`0011`),
which purges repos that went private, and the redacted key type (`0007`), which has to exist before
the first key is ever accepted rather than after the first leak.
