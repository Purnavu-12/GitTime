# 0011 — Public repositories first: P0 scope and its consequences

Status: accepted
Date: 2026-12-02
Related: 0001 (phasing), 0003 (multi-tenancy), 0008 (evidence format)
Revisit when: a prospect wants to pay for private-repo ingestion, or abuse costs exceed the model budget

---

## Decision

**P0 ingests public GitHub repositories only.** No GitHub App installation flow, no private-repo
access, and browsing is authentication-optional: paste a URL and watch it work.

## Why this is the right first move

Three reasons, in order of weight:

1. **The demo has no gate.** The product's whole problem is that nobody believes you can
   reconstruct *why* code exists until they see it done on a codebase they know. Asking someone to
   install a GitHub App on their org before they believe that is backwards. Pasting
   `facebook/react` is not.
2. **No security review on the critical path.** Private-repo ingestion plus a hosted model API is a
   conversation with someone's security team. Public-first removes that from launch without
   removing it from the roadmap.
3. **The unit economics invert in our favour.** A public repo's analysis is shared, so the second
   person to request `kubernetes/kubernetes` pays nothing. Marginal cost per new user on a popular
   repo approaches zero, which is what makes a free tier defensible rather than a slow bleed.

## The shared public corpus, and the exception it carves in 0003

`0003` §4 states that the rationale cache is **per-org**, because identical evidence across two
orgs is still a leak channel. For public repositories that reasoning does not apply: the evidence
is already public, so the derived rationale can be too.

So we introduce one sentinel tenant:

```sql
-- org_id = '00000000-0000-0000-0000-000000000000'  (PUBLIC_ORG)
CREATE POLICY read_public ON d_rationale FOR SELECT
  USING (org_id = current_setting('app.current_org')::uuid
         OR org_id = '00000000-0000-0000-0000-000000000000');
```

Public-repo rows are owned by `PUBLIC_ORG` and readable by everyone; writes still require the
ingestion role. Every other table follows the same pattern.

**This is safe only because of `0008`'s same-repo invariant.** A rationale may only cite evidence
from the repository it describes, at that repository's visibility level, and the validator rejects
any reference that violates it. Without that rule, a shared cache would be a route for private
evidence to surface in a public answer. The three notes have to be read together: the tenancy
exception in this note is load-bearing on the citation validator in 0008.

Private repos, when they arrive, keep the strict per-org cache. No schema change required — which
is exactly why `0003` puts `org_id` and RLS in the first migration even though P0 has one real
tenant. Retrofitting isolation is the expensive mistake; carrying an unused column is nearly free.

## Abuse, which is the real cost of an open front door

> **Amended by `0007` (bring your own API key).** The expensive attack described below no longer
> exists: inference is paid for with the user's own key. What remains is *our compute* — clone,
> parse, graph construction, indexing — which is bounded by CPU and storage rather than a token
> bill. The caps therefore stay, with more generous numbers and different reasoning. The current
> values live in `0007` §Abuse, recalculated; the table below is the original, kept for the
> rationale behind each control.
>
> `0007` also adds a requirement this note did not anticipate: because someone's key now pays to
> generate analysis that joins the shared corpus, the sharing must be an explicitly disclosed
> choice with a working opt-out.

Anyone can ask us to ingest `torvalds/linux` — roughly 1.3M commits — and bill our model budget for
the privilege. Mitigations, layered:

| Control | Value |
|---|---|
| Commit cap, anonymous | 5,000 commits; above that, sign in |
| Commit cap, signed-in free | 50,000 commits; above that, join the waitlist |
| Concurrent ingests | 1 per anonymous IP, 3 per account |
| Ingests per day | 3 anonymous / 10 free account |
| Reasoning generation | queued at low priority for anonymous requests; showcase repos are pre-warmed |
| Showcase allowlist | 8–10 famous repos fully pre-ingested, so the common path costs nothing |
| Dedup | a repo already ingested returns instantly and counts against nobody's quota |
| Global circuit breaker | hard stop on daily model spend, with a queued-not-failed UX |

The commit caps are the important ones, because ingestion cost is roughly linear in commits and
superlinear in touched-files-per-commit. `0007` (cost model) needs real numbers from a 50k-commit
ingest before these are more than educated guesses, and they are configuration, not constants.

## Authentication in P0

GitHub OAuth, **identity only, no repository scopes**. Signing in buys saved queries, pinned repos,
tuned risk weights, and higher quotas. It does not grant us access to anything. A user can read
every page without an account.

Server-side public reads use a pool of app-owned tokens (5,000 requests/hour each) rather than
unauthenticated calls, whose 60/hour limit is useless for ingestion. Token pool health is a
monitored metric, because exhausting it stalls every ingest at once.

## Content handling for public code

Public does not mean unencumbered, and licences vary per repo.

- We display **short attributed excerpts** with permalinks back to GitHub, never full source files,
  and never a redistributable copy of a repository.
- Generated rationales are our own analysis; the quoted evidence inside them is excerpt-length,
  capped at 280 characters by `0008`.
- We honour takedown requests and we record the repo licence on ingest so it is visible on the
  repo dashboard.

**Visibility drift is a hard requirement people forget.** A repo that was public when we ingested
it can be made private or deleted later. Without an installation we get no webhook, so a daily
visibility check runs over every ingested repo; on a 404 or a flip to private, that repo's data and
all derived rationales are purged within 24 hours and the pages return a tombstone explaining why.
Continuing to serve analysis of a repository someone has since made private would be
indefensible — and because the analysis is derived from the source, deleting the source has to
delete the derivation.

## What P0 deliberately does not build

- GitHub App installation and per-installation tokens → arrives with private repos
- Secret scrubbing before model egress → still written, but inert on public code; it must be live
  and tested *before* the first private repo, not after
- Seats, roles, and billing → `Organization` and `Membership` exist in the schema with one row
- Webhook-driven incremental sync → P0 polls on demand plus the daily visibility sweep

## Rejected alternatives

- **Private repos immediately.** The honest business, and a launch blocked behind a security review
  with nothing yet built to review.
- **Public repos with no accounts at all.** Simpler, but no quota enforcement and no saved state,
  which makes abuse unbounded and retention zero.
- **Cross-org cache sharing for everything.** Tempting on cost, catastrophic on the day a private
  evidence excerpt appears in another tenant's answer.
- **Allowlist-only (showcase repos, no arbitrary ingestion).** Removes abuse entirely and also
  removes the moment where a user points it at *their own* codebase and becomes a customer.
