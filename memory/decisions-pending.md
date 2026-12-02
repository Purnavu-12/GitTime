# Decisions pending promotion

Decisions made in conversation but not yet captured in a design note. Drain this list.
Each entry: what was decided, when, by whom, and which design note should absorb it.

| Date | Decision | Decided by | Promote to | Status |
|---|---|---|---|---|
| 2026-12-02 | Multi-tenant SaaS, not a hackathon demo | Purnavu | 0003 | ✅ promoted |
| 2026-12-02 | GitHub only in v1; keep a tracker interface for GitLab/Jira later | Purnavu | 0003 §3 | ✅ promoted |
| 2026-12-02 | Tier-1 languages = TS/JS + Python | Purnavu | needs 0011 language tiers | ⏳ pending |
| 2026-12-02 | Hosted model APIs, zero-retention providers only | Purnavu | 0003 §4 | ✅ promoted |
| 2026-12-02 | Symbol Biography is the hero page | Purnavu | 0002 §6.1 | ✅ promoted |
| 2026-12-02 | Cosmograph rejected — CC BY-NC bars commercial use | Kiro | 0002 §3.1, prior-art licence table | ✅ promoted |
| 2026-12-02 | Every visualization needs an accessible table twin (Canvas/WebGL expose nothing to assistive tech) | Kiro | 0002 §9 + AGENT.md invariant 10 | ✅ promoted |
| 2026-12-02 | Co-change is computed per `Change`, not per commit, to remove the squash-vs-merge confound | Kiro | math/cochange-coupling.md | ✅ promoted |

## Open, undecided

| Question | Why it matters | Needs |
|---|---|---|
| Public-repo free tier in P0, or GitHub App private repos immediately? | changes the auth surface and the demo story | Purnavu's call |
| Which hosted provider(s) for cheap-extraction vs synthesis? | cost model in 0007 depends on it | pricing comparison + no-training terms |
| Do we ship a `contents: write` scope for ADR→PR in v1? | affects the security review | Purnavu's call |
| Pricing unit: per repo, per seat, or per ingested commit? | shapes the budget-cap design | business decision |
