# 0006 — Dependency-graph snapshot cadence

Status: accepted
Date: 2026-12-02
Related: 0001 §3 (E5), 0005 (storage), 0012 (tiers)
Revisit when: users ask for architecture diffs between arbitrary adjacent commits, or storage per
repo exceeds 2GB

---

## Problem

The architecture map and blast radius need a dependency graph. The replay feature needs the graph
*over time*. The naive implementation — one graph per commit — is unaffordable:

```
50,000 commits × ~80,000 edges × ~60 bytes ≈ 240 GB per repo
```

Even with aggressive deduplication it is the wrong shape, because most commits change the
dependency structure not at all. A typo fix in a docstring produces an identical graph.

## Decision

**Snapshot at meaningful points, reconstruct between them from diffs.**

A snapshot is taken when any of these holds:

| Trigger | Why |
|---|---|
| A release or tag | the points users actually want to compare |
| Every 250 commits on the default branch | bounds reconstruction distance |
| A change with `architectural_impact ≥ 0.6` | the changes that *are* the story |
| A change that adds or removes a module-level dependency | structural inflection points |
| A user pins a date | on-demand, cached thereafter |
| First and last commit | boundaries |

On a 50k-commit repo this produces roughly 300–600 snapshots rather than 50,000. At ~80k edges each
and with edge-set deduplication between consecutive snapshots (most edges are unchanged, so we
store a base plus deltas), storage lands in the low hundreds of megabytes.

The impact-triggered snapshot is the one that makes replay feel intelligent rather than periodic:
the moments the animation pauses on are the moments something actually changed, because
`math/impact-score.md` picked them.

## Reconstruction between snapshots

For a commit between snapshots `S_a` and `S_b`, the graph is `S_a` plus the edge deltas implied by
the intervening diffs. Deltas are computed from E2's symbol changes: a changed import statement
produces an edge add or remove, and a deleted symbol removes its outgoing edges.

This is **approximate**, and the approximation has to be labelled. Reconstruction assumes the
import graph changes only where the diff touched an import or a symbol, which misses indirect
effects — a re-exported barrel file, a dynamic import resolved differently, a changed path alias in
`tsconfig.json`. So:

- Snapshot points are marked **exact** in the UI; interpolated points are marked **reconstructed**.
- The replay scrubber shows snapshot ticks, so a user can see where the ground truth is.
- Compare Snapshots (`0001` P12) refuses to run between two reconstructed points without
  materialising them first. An architecture diff computed from two approximations compounds both
  errors, and the page's entire claim is "here is what changed".

## Scope of a snapshot

Module-level edges always; symbol-level edges only for tier-1 files (`0012`). Symbol-level graphs
for a large repo are an order of magnitude bigger than module-level, and the architecture map's
`System` mode — the default — only needs modules. `Dense` mode loads symbol edges for the visible
cluster on demand rather than for the whole repo.

## Cost

Measured per snapshot, not per commit, which is the whole point:

```
parse cost   = touched files only, ASTs cached by blob_sha (0001 §3 E2)
snapshot cost= resolve imports across the full file tree at that commit ≈ O(files)
```

The second one is the expensive part, because import resolution needs the whole tree, not just the
diff. At ~10k files that is seconds, so 500 snapshots is tens of minutes of CPU — acceptable for a
one-time ingest, and it is why the cadence is 250 commits rather than 25.

## Incremental behaviour

New commits arriving on an already-ingested repo extend from the newest snapshot. A new snapshot is
cut when a trigger fires. Nothing earlier is recomputed, which keeps `AGENT.md` invariant #5
(incremental and resumable) intact.

Re-ingestion after an E2 or E5 change invalidates snapshots but **not** rationales, because
`0008`'s cache key is content-addressed on evidence rather than on snapshot ids. A graph
recomputation does not throw away analysis the user paid for with their own key, which matters more
now under `0007`.

## Rejected alternatives

- **Graph per commit.** Hundreds of gigabytes per repo to answer a question nobody asks. No user
  wants the dependency structure at an arbitrary intermediate commit; they want it at releases and
  at the moments something changed.
- **Only release snapshots.** Cheapest, and it leaves repos that never tag with two data points,
  plus reconstruction distances of thousands of commits.
- **Fixed cadence only (every N commits).** Simple and blind: it snapshots nothing in particular
  and misses the inflection points, which makes replay feel like a slideshow instead of a story.
- **Compute on demand, cache nothing.** Each architecture map view pays full import resolution.
  Fine for one user on one repo, fatal for a shared public corpus where the same repo is viewed
  repeatedly.
- **Store only deltas, no snapshots.** Reconstruction from the first commit for every query, and
  errors accumulate with no ground truth to re-anchor on.
