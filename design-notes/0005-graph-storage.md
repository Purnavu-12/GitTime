# 0005 — Graph storage: Postgres or a graph database

Status: accepted (provisional — benchmark required before P2 ships)
Date: 2026-12-02
Related: 0001 §3 (E5), 0009, math/blast-radius.md
Revisit when: a 6-hop blast-radius query on a 20k-symbol repo exceeds 500ms p95

---

## Problem

Two of our graphs need traversal, not just storage:

- **Dependency graph** — imports, calls, type references. Blast radius walks it forward and
  backward, 1 to 6 hops, with per-hop decay. Up to ~50k symbols and ~200k edges on a large repo,
  stored per snapshot rather than per commit (`0006`).
- **Commit DAG** — ancestry queries, merge-base, "which release first contained this commit". Up to
  ~500k nodes with low out-degree.

The question is whether this justifies a second datastore.

## Options

### A — Postgres with recursive CTEs (chosen)

```sql
WITH RECURSIVE reach AS (
  SELECT to_symbol, 1 AS hop, ARRAY[from_symbol] AS path
  FROM d_dependency_edge
  WHERE org_id = current_setting('app.current_org')::uuid
    AND snapshot_id = $1 AND from_symbol = $2
  UNION ALL
  SELECT e.to_symbol, r.hop + 1, r.path || e.from_symbol
  FROM d_dependency_edge e
  JOIN reach r ON e.from_symbol = r.to_symbol
  WHERE e.snapshot_id = $1 AND r.hop < $3
    AND NOT e.to_symbol = ANY(r.path)        -- cycle guard; graphs have cycles
)
SELECT to_symbol, min(hop) AS hop FROM reach GROUP BY to_symbol;
```

**For:** one datastore, one backup story, one migration path. RLS applies automatically, which is
decisive — `0003` requires tenant isolation enforced by the database, and a second store means a
second isolation mechanism to get right and to prove. Joining graph results to churn, ownership,
and co-change (all relational) happens in one query instead of two round trips and an application
join.

**Against:** recursive CTEs degrade past roughly 6 hops on dense graphs, materialise the full
intermediate set, and cannot do weighted shortest-path without extra work.

### B — Neo4j or Memgraph alongside Postgres

**For:** purpose-built traversal, Cypher is far more readable than the CTE above, native weighted
pathfinding.

**Against:** a second isolation mechanism for tenancy, dual writes to keep consistent, a second
operational surface, and cross-store joins in application code for every query that mixes graph
structure with relational metrics — which is most of them. Neo4j Community is GPL-3.0, which
`prior-art/README.md` flags as a problem for a commercial product.

### C — In-memory graph per request (igraph / NetworkX in the worker)

**For:** fastest traversal by a wide margin once loaded; the full algorithm library.

**Against:** load cost per request, and memory scaling with concurrent users on distinct repos.

## Decision

**Postgres recursive CTEs, with option C as the escape hatch** for anything the CTE cannot express.

The deciding argument is not performance, it is tenancy. `0003` makes row-level security the
mechanism that prevents cross-tenant reads, and a graph database would require re-implementing that
guarantee in a second system with a different security model. Trading a proven isolation boundary
for query ergonomics is the wrong trade for the one bug we cannot afford.

The performance objection is also smaller than it looks, because blast radius is bounded by design:
`math/blast-radius.md` caps the horizon at 6 hops, since influence decayed by `0.6^6` is below the
display threshold anyway. We are not running unbounded traversals.

### The escape hatch, concretely

When a query needs weighted shortest paths, centrality, or community detection — none of which are
on the P0 path — the worker loads the snapshot's edge list into igraph, computes, and writes the
result to a derived table. Precomputed at snapshot time, read relationally at request time. This
covers the architecture map's clustering without any live traversal at all.

## Required before P2 ships

A benchmark, not an assumption. On a repo with ~20k symbols and ~80k edges:

| Query | Budget |
|---|---|
| 3-hop forward reachability | < 80ms p95 |
| 6-hop forward reachability | < 500ms p95 |
| 6-hop reverse reachability | < 500ms p95 |
| commit ancestry, 500k nodes | < 50ms p95 |
| full snapshot edge load into igraph | < 2s |

Indexes: `(org_id, snapshot_id, from_symbol)` and the mirrored `(org_id, snapshot_id, to_symbol)`
for reverse walks. The reverse index is easy to forget and reverse reachability is the query blast
radius actually needs most — "what depends on me" rather than "what do I depend on".

If the 6-hop budget fails, the next move is **precomputed reachability at snapshot time** (a
materialised closure table truncated at 6 hops), not a graph database. That keeps one datastore and
one isolation mechanism, which is the point.

## Consequences

- One datastore through P2. Revisit only with the benchmark in hand.
- Every traversal query carries `snapshot_id`. Forgetting it silently walks edges from several
  points in history at once, producing a plausible and wrong answer — exactly the failure class
  this product exists to eliminate, so it gets a test.
- Cycle guards are mandatory. Real dependency graphs have cycles, and a CTE without the path check
  runs forever.
