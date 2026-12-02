# Decisions pending promotion

Decisions made in conversation but not yet captured in a design note. Drain this list.
Each entry: what was decided, when, by whom, and which design note should absorb it.

| Date | Decision | Decided by | Promoted to | Status |
|---|---|---|---|---|
| 2026-12-02 | Multi-tenant SaaS, not a hackathon demo | Purnavu | 0003 | ✅ |
| 2026-12-02 | GitHub only in v1; tracker interface for GitLab/Jira later | Purnavu | 0003 §3 | ✅ |
| 2026-12-02 | Tier-1 languages = TS/JS + Python | Purnavu | 0012 | ✅ |
| 2026-12-02 | Hosted models, not local | Purnavu | 0003 §4 | ✅ |
| 2026-12-02 | Symbol Biography is the hero page | Purnavu | 0002 §6.1 | ✅ |
| 2026-12-02 | P0 is public repositories only | Purnavu | 0011 | ✅ |
| 2026-12-02 | **Bring your own API key — no cost model, no billing** | Purnavu | 0007 | ✅ |
| 2026-12-02 | Cosmograph rejected — CC BY-NC bars commercial use | Kiro | 0002 §3.1, prior-art licence table | ✅ |
| 2026-12-02 | Every visualization needs an accessible table twin | Kiro | 0002 §9, invariant #10 | ✅ |
| 2026-12-02 | Co-change computed per `Change`, not per commit | Kiro | math/cochange-coupling.md | ✅ |
| 2026-12-02 | The model may only cite retrieval-assigned `eN` ids | Kiro | 0008, invariant #1 | ✅ |
| 2026-12-02 | Confidence computed from evidence, never self-reported | Kiro | 0008 | ✅ |
| 2026-12-02 | Symbol identity: precision over recall, zero false merges | Kiro | 0004, invariant #12 | ✅ |
| 2026-12-02 | E2 exact-body matching is commit-wide and precedes every name-based rule; tied candidates split | Kiro | 0004 matching cascade, math/symbol-identity.md | ✅ |
| 2026-12-02 | Daily visibility sweep purges repos gone private, within 24h | Kiro | 0011 | ✅ |
| 2026-12-02 | Public-repo rationales shared via `PUBLIC_ORG`, with disclosed consent and an opt-out | Kiro | 0011, 0007 | ✅ |
| 2026-12-02 | No user-supplied model endpoint URLs (SSRF) | Kiro | 0007, AGENT.md §8 | ✅ |
| 2026-12-02 | Ownership data is never aggregated per person; enforced by a test, not a guideline | Kiro | math/ownership-decay.md, papers/code-ownership.md | ✅ |
| 2026-12-02 | Postgres recursive CTEs over a graph DB — decided on tenancy, not performance | Kiro | 0005 | ✅ |
| 2026-12-02 | Lane layout is server-side, cached, served as binary windows | Kiro | 0009 | ✅ |
| 2026-12-02 | Impact score deliberately zero-weights lines changed and files changed | Kiro | math/impact-score.md | ✅ |

**The list is empty.** That is the intended state, and it will not last — the next conversation
will refill it.

## Open, undecided

| Question | Why it matters | Needs |
|---|---|---|
| Which 8–10 repos are the showcase allowlist? | under BYOK these are the only way to evaluate the product before handing over a key, so they are the whole first impression | pick for recognisability × messy history × tier-1 language |
| Are the `0007` caps right (5k anonymous / 100k signed-in commits)? | too low kills the demo, too high saturates the worker pool | real timings from an E1 ingest |
| Session-only or stored keys as the *presented* default? | 0007 says session-only, but it makes the hero page slower on first visit, which is the one thing we cannot afford | a judgement call once we can measure foreground generation latency |
| Do we need a landing page before the product works? | affects whether the showcase repos are the landing page or a section of it | Purnavu's call |
| Licence for this repository | it is currently unlicensed, which defaults to all rights reserved | business decision — intentionally not made by the agent |
| Repo name and domain | affects nothing technical, affects everything else | Purnavu's call |
