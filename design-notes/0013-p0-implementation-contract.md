# 0013 — P0 implementation contract: corpus tenancy and E1 vertical slice

Status: accepted
Date: 2026-12-02
Related: 0001, 0003, 0007, 0008, 0011
Revisit when: private-repository ingestion begins, or the first migration needs a new data class

---

## Problem

The design record defines the product clearly but leaves five contradictions at the first line of
code:

1. “Every table has `org_id`” cannot literally apply to the organization root or migration state.
2. “Public rows are readable by everyone” was broad enough to include credentials and control rows.
3. E1 was called an engine that both ingests facts and, by invariant, may only write derived rows.
4. Facts were append-only while public-to-private visibility drift requires hard deletion.
5. RLS prevented cross-tenant reads but did not prevent a row from referencing another tenant.

This note resolves them and defines one implementation slice narrow enough to finish and measure.

## Data classes

Every application table belongs to exactly one class. The class determines ownership and policy.

| Class | Examples | `org_id` | Public read | Writer |
|---|---|---:|---:|---|
| **policy root** | `organizations` | no; `id` is the policy root | only the `public_corpus` row | migration / admin service |
| **corpus fact** | repositories, commits, refs, actors, file changes | yes | only rows owned by `PUBLIC_ORG` whose repository remains public | ingestion service |
| **derived corpus** | commit order, rename chains, churn windows | yes | same as corpus facts | analysis worker |
| **tenant control** | memberships, subscriptions, saved views | yes | never | API service for current org |
| **secret** | provider-key ciphertext and DEK references | yes | never; not even to the owning browser | credential worker only |
| **operational** | ingest jobs, engine runs, checkpoints, leases | yes | sanitized read model only | API / worker service |
| **system** | `alembic_version` | no | never | migration tool |

The precise invariant is therefore:

> Every tenant- or corpus-owned application row carries `org_id`. Policy-root and system tables are
> a small explicit allowlist checked by schema validation. No table acquires a public-read branch
> merely because it has `org_id`.

## Tenant-safe relationships

RLS controls visibility; it does not enforce ownership of references. Every tenant-owned parent
has a unique key `(org_id, id)`, and every child foreign key includes the same `org_id`. Repository
children use `(org_id, repo_id, …)`. Cross-tenant references fail at the database constraint before
RLS or application validation is involved.

Polymorphic evidence references cannot use a normal foreign key. Their validator enforces the
same-repository, same-visibility rule from 0008, and a database trigger verifies the referenced
locator belongs to `(org_id, repo_id)` before insert.

## Anonymous request context

Anonymous traffic is not the owner of `PUBLIC_ORG`. Ownership and visibility are separate ideas.

- Every request opens a transaction and executes `SET LOCAL app.current_org = <uuid-or-empty>` and
  `SET LOCAL app.is_anonymous = true|false`.
- A missing org is represented by the empty string and read with
  `NULLIF(current_setting('app.current_org', true), '')::uuid`, avoiding cast errors.
- Public select policies test row ownership against the constant `PUBLIC_ORG`; they do not grant
  ownership semantics to the caller.
- Anonymous and normal API roles have no corpus write policy. Only the ingestion role writes public
  facts.
- `SET LOCAL` is transaction-scoped, so pooled connections cannot retain a previous request's org.

## E1 is ingestion plus derived analysis

E1 is split conceptually, even if it starts in one package:

- **`gittime_e1.ingest`** writes append-only primary facts: commits, parents, refs, actors, aliases,
  and file changes.
- **`gittime_e1.derive`** writes `d_*` rows: commit ordering, rename chains, revert links, and churn
  windows.

The invariant becomes: normal ingestion writes facts idempotently; analysis only writes derived
rows. Updating a fact is forbidden except for mutable provider metadata explicitly identified in
the schema (`repository.owner`, `name`, `default_branch`, visibility check timestamps).

## Append-only exceptions

Facts are append-only during normal operation. Three audited lifecycle operations may delete them:

1. organization deletion;
2. a public repository becomes private or disappears;
3. an operator executes a legal/privacy purge.

All three call one purge service, write a tombstone before deletion, and delete facts, derivations,
object-storage blobs, embeddings, and rationale cache entries as one tracked operation. “Append
only” never blocks a privacy obligation.

Force-pushed commits remain as historical facts while unreachable, because cited evidence may
still refer to them. They gain `reachable = false`; they are purged only by retention policy or one
of the operations above. Refs are mutable provider state and are upserted.

## Canonical repository identity

A repository is keyed by `(provider, provider_repository_id)`, using GitHub's immutable node/database
identity rather than `owner/name`. Owner, name, and clone URL are mutable metadata, so transfers and
renames preserve the corpus. A tenant's saved state is a `repository_subscription`; it never owns a
second copy of the public repository.

Concurrent intake uses a transaction advisory lock on the canonical repository id and an idempotency
key `(repo_id, requested_head, engine_version)`. Two users requesting the same ingest receive the
same job.

## Initial vertical slice

**Public GitHub URL → resumable E1 ingest → accessible commit timeline.**

Included:

- monorepo tooling, local Postgres and Redis, migrations, lint/build commands;
- first schema with RLS and tenant-safe foreign keys;
- strict canonical GitHub URL parsing;
- E1 local/remote repository walk with pygit2;
- idempotent batch persistence and checkpoint counters;
- API health, intake, job status, and commit-list endpoints;
- a high-end no-key landing surface and accessible timeline table;
- partial-availability states and URL-owned selection/filter state.

Excluded until the slice proves itself: API-key acceptance, issues/PRs, symbols, embeddings,
reasoning, dependency graphs, scores, and Canvas lane rendering. The timeline table is not a throwaway:
it is the permanent accessible twin required by invariant #10.

## Checkpoints and resume

A checkpoint is written after each committed batch of 500 commits. Its cursor is the full commit
OID last durably persisted plus engine version and requested head. Commit facts use conflict-ignore
inserts; counters are recomputed from durable rows on resume rather than trusted from the crashed
process. This makes replay safe even when a process dies between data commit and checkpoint update.

## Exit criteria

- Tooling commands documented in `AGENT.md` exist and run.
- The web application builds and the Python packages import and lint cleanly.
- The migration upgrades and downgrades on a disposable Postgres instance.
- RLS is forced on every corpus/control/operational table, with policy-root/system exceptions listed.
- Anonymous reads see public corpus facts and no control or operational internals.
- Cross-org foreign-key inserts fail.
- A local git repository can be walked deterministically and produces commit, parent, ref, actor,
  and file-change facts.
- Killing and replaying a batch does not duplicate facts.
- No numeric risk or impact score appears: all math is still uncalibrated.

## Rejected alternatives

- **Create the full blueprint schema now.** It would freeze assumptions for E2–E8 before any ingest
  timing exists and create dozens of unused policies to get wrong.
- **Treat anonymous traffic as `PUBLIC_ORG`.** Conflates visibility with ownership and makes a future
  write policy mistake catastrophic.
- **Rely on RLS without composite foreign keys.** Prevents reads, not cross-tenant references.
- **Accept API keys in the first slice.** Adds custody risk before a single reasoning feature can use
  the credential.
- **Build the Canvas graph first.** A beautiful renderer over an unproven ingestion model is a demo,
  not a foundation.
