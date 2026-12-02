# Decisions pending promotion

Decisions made in conversation but not yet captured in a design note. Drain this list.
Each entry: what was decided, when, by whom, and which design note should absorb it.

| Date | Decision | Decided by | Promote to | Status |
|---|---|---|---|---|
| 2026-12-02 | Multi-tenant SaaS, not a hackathon demo | Purnavu | 0003 | ✅ promoted |
| 2026-12-02 | GitHub only in v1; keep a tracker interface for GitLab/Jira later | Purnavu | 0003 §3 | ✅ promoted |
| 2026-12-02 | Tier-1 languages = TS/JS + Python | Purnavu | needs 0012 language tiers | ⏳ pending |
| 2026-12-02 | Hosted model APIs, zero-retention providers only | Purnavu | 0003 §4 | ✅ promoted |
| 2026-12-02 | Symbol Biography is the hero page | Purnavu | 0002 §6.1 | ✅ promoted |
| 2026-12-02 | Cosmograph rejected — CC BY-NC bars commercial use | Kiro | 0002 §3.1, prior-art licence table | ✅ promoted |
| 2026-12-02 | Every visualization needs an accessible table twin | Kiro | 0002 §9 + invariant #10 | ✅ promoted |
| 2026-12-02 | Co-change computed per `Change`, not per commit | Kiro | math/cochange-coupling.md | ✅ promoted |
| 2026-12-02 | **P0 is public repositories only** | Purnavu | 0011 | ✅ promoted |
| 2026-12-02 | Public-repo rationales are shared across tenants via a `PUBLIC_ORG` sentinel — a narrow exception to 0003's per-org cache | Kiro | 0011 + invariant #6 | ✅ promoted |
| 2026-12-02 | The model may only cite retrieval-assigned `eN` ids; it never writes an identifier | Kiro | 0008 + invariant #1 | ✅ promoted |
| 2026-12-02 | Confidence is computed from the evidence set; the model can lower it, never raise it | Kiro | 0008 | ✅ promoted |
| 2026-12-02 | Symbol identity optimises precision over recall; zero false merges is the gate | Kiro | 0004 + invariant #12 | ✅ promoted |
| 2026-12-02 | Daily visibility sweep purges repos that went private or were deleted, within 24h | Kiro | 0011 | ✅ promoted |

## Open, undecided

| Question | Why it matters | Needs |
|---|---|---|
| Which hosted provider(s) for cheap-extraction vs synthesis? | the 0007 cost model depends on it | pricing comparison + no-training contractual terms |
| Pricing unit: per repo, per seat, or per ingested commit? | shapes the budget-cap design and the free-tier boundary | business decision |
| Are the 0011 quotas (5k commits anonymous / 50k signed-in) right? | too low kills the demo, too high burns the budget | real timings and spend from an E1 ingest |
| Do we ship a `contents: write` scope for ADR→PR? | affects the eventual security review | deferred with private repos — not a P0 question any more |
| Which 8–10 repos are the showcase allowlist? | they are the first impression and they must be pre-warmed | pick for recognisability × messy history × tier-1 language |
