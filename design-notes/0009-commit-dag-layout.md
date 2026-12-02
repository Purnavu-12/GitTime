# 0009 — Commit-DAG lane layout

Status: accepted
Date: 2026-12-02
Related: 0002 §6.2 (Timeline), 0005 (storage)
Revisit when: a repo's layout exceeds 2s to compute, or users need lane layout for a filtered
subgraph computed client-side

---

## Problem

The Timeline renders a GitKraken-style lane graph: one row per commit, each commit on a horizontal
lane, edges connecting parents to children, lanes reused once free. It must scroll at 60fps over
100k+ commits and recompute when the user changes the impact threshold or a filter.

Laying this out in the browser is the obvious approach and the wrong one. Lane assignment is
inherently sequential over the whole DAG in topological order, so it cannot be windowed: the lane a
commit sits on depends on every commit before it. A client that only has rows 40,000–40,100 cannot
compute their lanes.

## Decision

**Lane layout is computed server-side once per (repo, branch-set, filter-signature), cached, and
served as a compact binary window.** The client renders; it never lays out.

### Algorithm

Single pass over commits in reverse chronological order with a topological tiebreak (newest first,
which is the order the user scrolls):

```
lanes: list[Optional[sha]] = []          # lane index -> sha this lane is reserved for
for commit in commits_newest_first:
    lane = index of commit.sha in lanes, else first free lane, else append
    emit Row(sha, lane, parent_lanes=[...])
    lanes[lane] = commit.parents[0] if commit.parents else None    # first parent continues the lane
    for p in commit.parents[1:]:                                   # merge parents branch off
        lanes[first_free_lane()] = p
    release lanes whose reserved sha has already been emitted
```

First-parent continuity is what makes `main` stay on lane 0 for the entire history, which is the
single most important visual property — a mainline that wanders between lanes makes the whole graph
unreadable. Merge parents get the lowest free lane, so active branches cluster left and stale ones
drift right.

**Lane-count cap.** Repos with hundreds of concurrent branches produce hundreds of lanes, and
beyond about 14 the graph is noise. Past the cap, additional lanes collapse into a single
"overflow" column with a count badge, and the ref rail is the way to bring a specific branch into
a real lane. Honest degradation beats an unreadable 200-lane render.

### Wire format

Rows are fixed-width binary, not JSON. At 100k commits, JSON row objects cost megabytes and parse
time we cannot spare:

```
row: u32 index | u8 lane | u8 parent_count | u8[4] parent_lanes | u32 impact_q8 | u8 flags
     flags: is_merge | is_revert | has_decision | has_release | is_filtered_out
```

16 bytes per row, so a 10k-row window is 160KB, and the client reads it into a typed array and
draws directly from it. The commit metadata (subject, author, date) streams separately as JSON for
the visible window only, because that is what the user reads and it is 20 rows at a time.

### Filtering without recomputing

The impact-threshold slider is the interaction that must stay instant. Recomputing lanes for every
slider position would be hopeless, so **lanes are computed once for the unfiltered graph** and
filtering only hides rows. A hidden row's edges pass through as a dashed continuation, which also
communicates something true: commits were skipped here.

Path and author filters work the same way. A filter that changes the *set of branches* in view
does change the layout and does invalidate the cache — that is the one case that recomputes, and it
is rare enough to show a brief progress state.

### Caching

Cache key: `(repo_id, branch_set_hash, head_sha, lane_cap)`. Stored as a blob in object storage
under `{org_id}/{repo_id}/layout/`, served through a signed URL with range requests so the client
fetches only the window it needs. New commits append rather than invalidate, because the pass runs
newest-first — new commits go at the front, and only the lanes still open at the old head need
reconciling.

## Client rendering

Canvas2D, one draw call per frame over the visible window plus a 50-row overscan. Rows are 28px at
comfortable density, 22px at compact. Edges are drawn as bezier segments between lane centres with
a per-lane colour from the categorical palette in `0002` §4.2, keyed on lane index so a branch
keeps its colour while it exists.

Zero React re-renders during scroll (`0002` §8). Scroll position drives a ref, the ref drives the
draw loop, and React only re-renders when the *selection* changes. The selected commit's row and
its evidence panel are React; the graph is not.

Hit testing uses the same typed array: pointer y → row index → lane, so there is no DOM and no
quadtree.

## Accessibility

Per `AGENT.md` invariant #10, the Timeline ships a table twin: a virtualised list of commits with
columns for date, author, subject, classification, impact, and refs, fully keyboard navigable, with
`J/K` moving selection in both views interchangeably. Lane topology is not conveyed in the table —
it is decorative information that the graph shows and the table reasonably omits — but ancestry is
available per row as "parents" links.

## Rejected alternatives

- **Client-side layout.** Cannot window a sequential algorithm; the first paint would require
  shipping the whole DAG.
- **Layout in a Web Worker.** Moves the problem off the main thread and still needs the whole DAG
  in the browser.
- **JSON rows.** Parse cost and transfer size, for data the client treats as numbers anyway.
- **Recompute layout per filter change.** Kills the impact slider, which is the Timeline's main
  differentiator over GitKraken.
- **Uncapped lanes.** Faithful to the DAG and useless to the reader.
- **DOM or SVG rows.** [SVG's interactive ceiling is around 2,000 nodes](https://strapi.io/blog/chart-libraries);
  we need fifty times that.
