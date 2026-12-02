# Project state

Last updated: 2026-12-02
Phase: **P0 foundation — first vertical slice implemented and locally verified**

## What exists

The repository now implements the first real path through the product:

```text
public GitHub URL
  → immutable GitHub repository + head identity
  → deduplicated, resumable RQ ingestion job
  → deterministic pygit2 E1 walk
  → Postgres facts protected by forced RLS and tenant-safe foreign keys
  → FastAPI progress / commit read models
  → high-end no-key landing page and accessible timeline table
```

The implementation lives in `apps/web`, `apps/api`, `engines/e1_git`, `packages/core`,
`services/worker`, and `infra/migrations`. Design note 0013 records the implementation contract and
resolves the data-policy contradictions found before scaffolding.

## Security properties now represented in code

- API, ingestion, and migration use separate PostgreSQL roles and DSNs. Runtime roles are not
  superusers and cannot bypass RLS.
- Write authorization is based on database-role membership (`pg_has_role`), not on a caller-set
  session variable.
- Every repository child foreign key carries `(org_id, repo_id)` so cross-tenant references fail at
  the constraint.
- Public read policies apply only to corpus tables. Actor aliases, checkpoints, purge tombstones,
  and raw operational details are not public.
- Request tenant context is transaction-local, so pooled connections cannot retain it.
- Public-to-private drift is checked daily by RQ cron. Purge writes a tombstone then cascades facts.
- API keys are not accepted yet. The redacted type exists, but custody does not enter the system
  before a reasoning feature can use the credential.

## Ingestion properties now represented in code

- Intake resolves the default branch to an immutable commit SHA before creating a job.
- Repeated intake deduplicates by repository, requested SHA, and engine version.
- Failed jobs are retried under the same database job id, so their checkpoint remains connected.
- Batches are 500 commits. File-change ids are deterministic, making replay idempotent.
- Retry consumes the durable checkpoint instead of walking already committed batches again.
- New heads mark previous commits unreachable; the completed walk marks the current graph reachable.
- Refs are replaced at job start, so a partial or failed ingest does not retain stale labels.
- Annotated tags peel to commits. Author time and commit time remain separate; timeline sorting and
  display both use commit time, with authored time available as context.

## Product surface now represented in code

- **E2 symbol identity (standalone engine).** Exact body matching runs commit-wide before any
  name-based rule; only unique reciprocal candidates continue. Python, JavaScript, TypeScript and
  TSX parsing produces deterministic signatures, token-body hashes, 5-gram shingles and 64-value
  MinHash sketches. Ambiguity splits rather than guesses.
- **Evidence wire format and commit evidence.** Retrieval-owned `eN` ids, normalized excerpt
  hashes, order-independent evidence hashes, repository/visibility provenance validation,
  per-sentence citation validation, and evidence-derived confidence now live in `packages/core`.
  Selecting a commit quotes its stored message as `e1`, opens an accessible evidence detail,
  and lists the files the git diff touched. This is factual evidence, not generated rationale.
- Stable cursor pagination prevents durable rows arriving during ingestion from shifting older
  commit pages. Selected-commit detail failures degrade only the evidence rail, not the timeline.
- Dark-first OKLCH token system, no raw hex colours, reduced-motion support.
- Public-repository landing form with strict GitHub URL validation and no API-key field.
- Three-pane repository shell, ingest progress, honest partial states, evidence rail.
- Semantic commit table, URL-owned filters/selection, J/K navigation, copyable SHAs, ancestry links.
- Server-side subject/SHA/author filtering rather than filtering only the first fetched page.
- Preview data is explicit. A configured production API failure reaches the error boundary and is
  never silently replaced by synthetic facts.

## Validation completed

- `make lint` — Ruff, formatting, strict mypy, design-token lint, ESLint, strict TypeScript: pass.
- `make test` — 53 deterministic checks across E2 identity, evidence validation, and cursor
  pagination: pass.
- `make build` — Next.js 16 production build: pass; four routes generated.
- `make context-lint` — 13 notes indexed and 12 documented commands present: pass.
- E1 smoke walk over this repository: 4 commits, 6 refs, 2 actors, 63 file changes: pass.
- E2 standalone adversarial suite: 35 checks across Python, JavaScript, TypeScript and TSX: pass.
  This is a source-transition regression core, not yet the complete hand-built git fixture history.
  It covers name swaps, same-name and similar-name replacements, copied-body and cross-kind guards,
  owner scope, reciprocal ambiguity, rename+edit, formatting/docstring stability, tiny-body guards,
  damaged parses and declaration exclusions.
- FastAPI and RQ cron imports: pass.
- Alembic offline render: pass, with 12 forced-RLS tables and 26 role-membership checks.
- `git diff --check`: pass.

The authoring sandbox has no working container runtime, so the online PostgreSQL migration cannot be
run locally. CI starts pgvector/Postgres, migrates up, runs `scripts/security_smoke.py` against real
roles and RLS, migrates down, then migrates up again.

## What remains deliberately unbuilt

- E2 persistence and E1 changed-blob/hunk integration
- render-time evidence re-verification and diff-hunk evidence
- generated rationales, which still require E7 retrieval and E8 eval sets
- the remainder of the full 30-refactoring-per-language calibration corpus
- Symbol Biography, the hero page
- GitHub issues / PRs / review ingestion
- E7 embeddings and E8 evidence-constrained reasoning
- API-key acceptance and envelope-encrypted storage
- Canvas commit lanes (the accessible table is permanent, not a placeholder)
- Dependency snapshots, blast radius, calibrated scores
- Private repositories, GitHub App installation, seats, billing

All `math/` values remain uncalibrated. The UI must not display numeric risk or impact scores.

## Next actions

1. Merge the commit-evidence slice and let CI exercise the new migration on real PostgreSQL with
   forced RLS roles.
2. Expand the E2 suite from the current adversarial core to the complete 30 transitions per
   language, then sweep thresholds and record the nearest false-merge margin.
3. Integrate E1 changed blobs, persisted hunks and rename chains into forward E2 processing.
4. Ingest one pinned ~50k-commit public repository and record time, peak RSS, DB size, API calls,
   and file-change throughput. Use the result to revisit caps and snapshot cadence.
5. Implement render-time evidence re-verification and diff-hunk storage, then begin the Symbol
   Biography UI. The evidence schema and factual commit evidence are now implemented; generated
   rationale remains blocked on retrieval and evals.

## Open decisions

See `memory/decisions-pending.md`. Showcase repositories and the repository licence are the two
product calls that matter before a public launch; neither blocks E2.
