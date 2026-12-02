# Project state

Last updated: 2026-12-02
Phase: **pre-P0 — design complete on the critical path, no code written**

## Where we are

Design and context scaffolding only. No application code, no migrations, no CI.

Six design notes accepted: blueprint (0001), frontend design system (0002), multi-tenancy (0003),
symbol identity (0004), evidence citation format (0008), public-first P0 scope (0011). The founding
product questions are all answered and recorded in `AGENT.md` §2.

## Settled

- Multi-tenant SaaS. RLS and `org_id` from the first migration.
- **P0 ingests public GitHub repositories only.** No install flow, auth-optional browsing, shared
  public corpus under a `PUBLIC_ORG` sentinel tenant.
- GitHub only in v1, behind a tracker interface.
- Tier-1 languages: TypeScript/JavaScript and Python.
- Hosted model APIs, zero-retention providers only, per-org budget caps.
- Hero page: Symbol Biography.
- Frontend stack locked in 0002. Cosmograph rejected on licence grounds (CC BY-NC).
- Evidence format locked in 0008: the model cites opaque `eN` ids and never authors identifiers;
  confidence is computed from the evidence set, not self-reported.
- Symbol identity targets zero false merges, accepting ≤10% false splits.

## How the three newest notes interlock

`0011` carves a shared-cache exception out of `0003`'s strict per-org isolation. That exception is
safe **only** because `0008` forbids an evidence reference from crossing a repository or visibility
boundary. Changing any one of them requires re-reading the other two. Both are now `AGENT.md`
invariants (#6 and #11) so the coupling is visible to anyone who never opens the notes.

## In flight

Nothing. The critical-path design work is done; implementation has not started.

## Blockers

None. The P0 auth question is resolved (public-first).

## Next actions

1. Scaffold the monorepo per `AGENT.md` §4. First migration includes `org_id` + RLS on every table,
   the `PUBLIC_ORG` sentinel, and the two-org negative test.
2. Build **E1** (git archaeologist) and prove ingestion on a 50k-commit public repo. Record real
   per-engine timings — they are the input to `0007` (cost model), and the quotas in `0011` are
   guesses until then.
3. Build the **0004 fixture repository** (30 known refactorings) *before* E2. The name-swap case is
   the one that breaks naive implementations, so it goes in first.
4. Build **E2** against that suite. Gate: zero false merges.
5. Write `0007` (cost model) and `0012` (language tiers) once E1/E2 timings exist.
6. Only then start the Symbol Biography UI.

## Notes for whoever picks this up

Build order is deliberately riskiest-first. The temptation is to build the Symbol Biography page
early because it demos well, but it is only as good as E2's matching. A beautiful biography that
silently merges two unrelated functions is worse than no page at all — the user cannot tell.

The daily visibility sweep from `0011` (purge repos that went private or were deleted) is easy to
defer and must not be. It is a commitment to people whose code we analysed, not a feature.
