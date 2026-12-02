# Project state

Last updated: 2026-12-02
Phase: **pre-P0 — design complete, no code written**

## Where we are

The repo contains design and context scaffolding only. One commit of substance (a README) existed
before today. No application code, no migrations, no CI.

Three design notes are in place: the blueprint (0001), the frontend design system (0002), and
multi-tenancy (0003). The five founding product questions are answered and recorded in
`AGENT.md` §2.

## Settled

- Multi-tenant SaaS, not a demo. RLS from the first migration.
- GitHub only in v1, behind a tracker interface.
- Tier-1 languages: TypeScript/JavaScript and Python.
- Hosted model APIs, zero-retention providers only, per-org budget caps.
- Hero page: Symbol Biography.
- Frontend stack locked in 0002. Cosmograph rejected on licence grounds (CC BY-NC).

## In flight

Nothing. Awaiting a decision on what to build first.

## Blockers

None technical. One open product question: whether P0 targets a public-repo free tier (cheap
acquisition, no auth complexity on day one) or goes straight to GitHub App installation for private
repos (slower to demo, but the actual business).

## Next actions

1. Write `design-notes/0008-evidence-citation-format.md`. It blocks both E8 and the frontend
   `<Evidence>` component, so it is the real critical path.
2. Write `0004-symbol-identity.md` — riskiest engine, and the hero page depends on it entirely.
3. Scaffold the monorepo per `AGENT.md` §4 with the first migration including RLS plus the two-org
   negative test.
4. Build E1 and prove ingestion on a 50k-commit repo before any UI work.
5. Decide the P0 auth question in Blockers above.

## Notes for whoever picks this up

Build order is deliberately riskiest-first. The temptation is to build the Symbol Biography page
early because it demos well, but it is only as good as E2's symbol-identity matching. A beautiful
biography that breaks at the first rename is worse than no page.
