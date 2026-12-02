# 0007 — Bring your own API key

Status: accepted
Date: 2026-12-02
Replaces: the "LLM cost model and budget enforcement" note that previously held this number
Related: 0003 (model boundary), 0011 (public-first), 0008 (rationale cache)
Revisit when: we offer a managed tier, or a provider changes key-scoping semantics

---

## Decision

**The user supplies their own model API key.** They paste a key, paste a GitHub URL, and use
GitTime. We never pay for inference, so there is no cost model, no budget caps, no metering, and
no billing in the product.

This deletes a whole subsystem and replaces it with a security problem. The security problem is
smaller, but it is sharper: **a user's API key is now the most sensitive data we hold**, and
mishandling it is a direct financial loss for them.

## What this changes

| Previously | Now |
|---|---|
| Per-org model budget caps, circuit breakers, spend telemetry | gone — the provider's own limits apply, and they are the user's to manage |
| Provider choice is ours; zero-retention contracts are our obligation | provider choice is the user's; we surface the retention implications and link the provider's policy |
| Abuse means burning *our* money | abuse means burning *our compute* — different ceiling, different controls (see §5) |
| Cheap-model extraction + expensive-model synthesis to control spend | still the right architecture, now for latency and the user's bill rather than ours |
| Pricing unit was an open question | moot for P0. If we ever charge, it is for private repos and hosted compute, not tokens |

Note the one thing that does **not** change: minimised prompts. `0003` §4 requires structural
summaries and specific hunks rather than whole files. That was justified on cost and security
together, and the security half still stands — plus it is now the user's bill we are protecting,
which is a better reason to be disciplined, not a worse one.

## Key handling

Two modes. The default is the safe one; the convenient one is opt-in and explained.

### Mode A — session only (default)

The key lives in the browser, is sent per request over TLS, is used in process memory, and is never
written to our storage. Zero liability for us, zero trust required from the user.

Cost: reasoning can only run while the tab is open, because there is no key available to a
background worker. Since `0001` schedules expensive rationale generation as background jobs at
ingest time, session-only mode degrades to **foreground generation on demand** — the Symbol
Biography generates its rationales as you open it, streaming, rather than having them pre-warmed.
That is a slower first visit, and it is an honest trade we show on the settings screen.

### Mode B — stored, opt-in

Envelope encryption, because this is the mode that makes the product feel instant:

```
plaintext key ──encrypt──▶ ciphertext (Postgres)
                  ▲
          per-user DEK ──wrapped by──▶ KMS master key (never leaves the KMS)
```

- Decryption happens only inside a worker process, only for the duration of one call.
- The key is **write-only from the client's perspective.** Once submitted it is never returned, not
  even to its owner. The UI shows the provider, the last four characters, and the creation date.
- Every use is written to an audit log the user can read: timestamp, repo, reasoning task, token
  count reported by the provider.
- One-click revoke, and deletion is immediate rather than soft.
- Account deletion destroys the DEK, which makes the ciphertext permanently unreadable regardless
  of what any backup retains.

### Rules that apply to both modes

1. **Never logged. Ever.** The key is a redacted type in our codebase — its `__repr__` and
   `__str__` return `<ApiKey provider=… ****1234>`, so it cannot leak through an exception trace, a
   structured log, or an error reporter. This is enforced by the type, not by remembering.
2. **Never in a URL, a query string, or a cache key.** `0008`'s `evidence_hash` and the rationale
   cache key contain no key material and no user identity.
3. **Provider endpoint allowlist.** We call known provider hosts only. A user-supplied base URL
   would turn GitTime into an authenticated SSRF proxy, and "custom endpoint" is exactly the
   feature request that sounds harmless and opens our network to the internet. If self-hosted
   models are ever supported it is via an explicit, reviewed adapter, not a free-text field.
4. **Validated before stored.** A cheap no-op call confirms the key works and identifies the
   provider, so a user does not discover a typo twenty minutes into an ingest.
5. **Rate-limited per key.** If a key is stolen elsewhere and used against us, we must not be the
   amplifier that drains it.
6. **Scoped-key guidance in the UI.** Where a provider supports restricted keys with spend limits,
   we tell the user to use one. The best protection against our own bugs is a key that cannot do
   much damage.

## The shared public corpus needs explicit consent now

`0011` shares public-repo rationales across all users via the `PUBLIC_ORG` sentinel, which was an
easy call when we paid for generation. With BYOK the question becomes: **user A's key paid to
analyse `facebook/react` — does user B read that analysis for free?**

Yes, and that must be a disclosed choice rather than a discovery.

- At key entry, in plain words: analysis you generate for a **public** repository joins a shared
  corpus that other users can read, and in exchange you read everything others have already
  generated. Most popular repos will already be analysed, so most users consume far more than they
  contribute.
- **Opt-out exists** and keeps your rationales readable only by you. It is not the default, and the
  UI is honest that opting out means paying to regenerate analysis that already exists.
- This disclosure is a first-run screen, not a line in a terms document. Quietly spending someone's
  API credit to build an asset for other people would be indefensible however legal it was.

Private repos, when they arrive, never contribute to the shared corpus. That is already enforced by
`0008`'s same-repo, same-visibility invariant.

## Abuse, recalculated

The expensive attack is gone: a user who asks us to analyse the Linux kernel now spends their own
money on inference. What remains is **our compute** — clone, parse, graph construction, indexing —
which is bounded by CPU and storage rather than by a token bill.

So the `0011` caps stay, with different reasoning and more generous numbers:

| Control | P0 value | Bound by |
|---|---|---|
| Commit cap, anonymous | 5,000 | ingest CPU and queue fairness |
| Commit cap, signed-in | 100,000 (up from 50,000 — no model spend to protect) | storage and parse time |
| Concurrent ingests | 1 anonymous / 3 signed-in | worker pool |
| Ingests per day | 3 anonymous / 20 signed-in | worker pool |
| Embedding generation | uses the user's key, so it is their cost and their rate limit | — |
| Reasoning generation | the user's key, their cost, their provider's limits | — |
| Storage per account | soft cap with a warning, then read-only | our disk |

The global model-spend circuit breaker is deleted. A worker-pool saturation guard replaces it, and
the user-facing behaviour is "queued", never "failed".

## Consequences

- **Onboarding gains a step.** Landing page is now: paste a GitHub URL → paste a key (or browse a
  pre-analysed showcase repo with no key at all). Showcase repos matter much more under BYOK,
  because they are the only way to evaluate the product before handing over a credential. They must
  be fully pre-analysed and reachable with zero setup.
- **Degraded mode must be a designed state, not an error.** Without a key, every git- and
  structure-derived feature still works: Timeline, Architecture Map, Blast Radius, hotspots,
  ownership, co-change, blame. Only the generated prose is missing. `0002`'s empty states need a
  distinct "add a key to see the reasoning" treatment that does not make the page look broken,
  because a large share of users will live in this mode.
- **A failing key is the user's problem to see.** Provider 401, 429, and quota errors surface
  verbatim with the provider's own message. Wrapping them in our own copy would hide the only
  information that lets the user fix it.
- **Our telemetry loses token counts as a cost signal** and keeps them as a quality signal. We
  still record tokens per task to catch retrieval bloat.

## Rejected alternatives

- **Managed inference with metering and billing.** Better product, and it requires a cost model, a
  billing integration, provider contracts, and fraud handling before anyone can try the thing.
  Revisit as a paid tier once the free path proves demand.
- **Session-only keys with no stored option.** Cleanest security posture, and it forecloses
  pre-warmed background analysis, which is most of what makes the hero page feel instant.
- **Stored keys as the default.** Convenient, and it takes custody of a financial credential from
  users who never consciously agreed to it.
- **Per-user rationale cache (no sharing).** Avoids the consent conversation entirely and makes
  every user pay to rediscover the same facts about `react`. The consent conversation is cheaper.
- **Custom provider base URLs.** A one-line feature and an SSRF hole.
