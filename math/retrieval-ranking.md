# Retrieval, ranking, and token budget

Status: draft
Last updated: 2026-12-02
Feeds: E7 (hybrid index), E8 (all reasoning tasks), the Ask page
Related: `design-notes/0008-evidence-citation-format.md`

## What it measures

Which evidence chunks to put in front of the model, in what order, within a token budget — and it
determines the `eN` ids the model is permitted to cite, so retrieval quality is an upper bound on
answer quality.

**What it does not measure:** whether the model will reason correctly from them. That is what the
eval sets are for.

## Chunking, per source kind

Chunk boundaries follow the artifact's own structure rather than a fixed window, because an issue
thread split mid-comment produces a chunk whose provenance is ambiguous and whose excerpt cannot be
cited cleanly under `0008`.

| Source | Chunk unit | Rationale |
|---|---|---|
| Commit message | whole message | already short and self-contained |
| PR / issue body | whole body, split at headings if > 1500 tokens | the body is one authored statement |
| PR / issue comment | one comment | citable as `#512#c8812`; splitting breaks attribution |
| Review comment | one comment, with its file and line attached | the file anchor is most of its value |
| Doc | one heading section | matches `0008`'s `#L{a}-L{b}` locator |
| Symbol | signature + docstring, body excluded | bodies are retrieved via diff hunks when needed |
| Diff hunk | one hunk | the citable unit |
| Release notes | one entry | |

## Hybrid retrieval

BM25 (Postgres full-text) and dense vectors (pgvector) run independently and are fused with
Reciprocal Rank Fusion:

```
RRF(d) = Σ_r  1 / (k + rank_r(d))          k = 60
```

RRF rather than score normalisation, because BM25 and cosine scores are not on comparable scales
and any attempt to normalise them introduces a tuning parameter per corpus. RRF only needs ranks,
which is exactly the robustness we want when a repo could be anything.

Both arms matter and they fail differently. BM25 finds `resolveAuthToken` when the user types
`resolveAuthToken` — dense retrieval often will not, because identifiers tokenise poorly. Dense
retrieval finds "why do we validate tokens twice" against a comment that never uses those words.
Dropping either arm visibly degrades one class of query.

### Mandatory filters, applied in SQL

```sql
WHERE org_id = $org AND repo_id = $repo
```

Inside the query, never as post-processing. An ANN search that ignores the filter and discards rows
afterward returns fewer results than requested and, worse, is one bug away from a leak. This also
enforces `0008`'s same-repo invariant at the retrieval layer, which is where it should live — the
validator downstream is the second line of defence, not the first.

## Task-specific recipes

Generic retrieval produces generic answers, so each reasoning task has a fixed allocation. For
`explain_symbol_origin`:

| Slot | Chunks | Why |
|---|---|---|
| birth commit message | 1 | mandatory |
| PR body of the birth change | 1 | usually the rationale |
| linked issue bodies | up to 2 | the stated problem |
| review comments on the birth PR | up to 4 | rejected alternatives live here |
| docs changed in the same window | up to 2 | declared intent |
| sibling symbols created together | up to 3 | the shape of the decision |
| semantic search over all history | up to 4 | catches later explanations |
| metrics (`0008` metric kind) | up to 2 | churn, fix count |

Structured slots first, semantic search last and only as a supplement. The structured slots are
precision; semantic search is recall, and letting it dominate is how an explanation becomes vague.

## Token budget

```
total prompt budget          ≈ 12,000 tokens
  system + schema + persona     ~1,200
  structural summary of change  ~1,500
  evidence (≤ 24 refs)          ~7,500      excerpts capped at 280 chars by 0008
  diff hunks                    ~1,500
  headroom                        ~300
```

Allocation is per recipe and enforced before the call, not by truncating mid-prompt. If a slot
overflows, the lowest-ranked chunk in that slot is dropped, which keeps the slot proportions intact
— truncating the tail would silently delete the metrics slot that happens to serialise last.

Under `0007` the user pays for these tokens, which changes the incentive but not the design: a
tighter prompt was already the right engineering, and now it is also courtesy.

## Assumptions

1. Embeddings are available. Under `0007` they are generated with the user's key, so a
   no-key session has **BM25 only**. The Ask page must work in that degraded mode and say so.
2. Chunk-level provenance is preserved end to end. Without it, nothing is citable.
3. The repo's natural language is English. Measure before claiming otherwise.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Repo with no PR descriptions or issues | structured slots empty, semantic search fills the prompt with weak context | detect and degrade: the task returns a thin answer with a populated `could_not_find`, rather than a confident one |
| Very long issue threads (300 comments) | one thread floods the evidence set | per-slot caps; also cap per-source-document contribution to 4 chunks |
| Duplicate content (bot comments, templates) | wastes budget | near-duplicate suppression via MinHash before fusion |
| Identifier queries | dense arm returns noise | BM25 arm carries these; never ship dense-only |
| Non-English threads | both arms degrade | measured, not assumed |
| No embeddings (no key) | dense arm absent | BM25-only mode, labelled in the UI |

## Calibration

`k = 60` is the RRF literature default and is left alone until there is evidence to move it.
Slot allocations are tuned against the E8 eval sets: for each eval case, whether the required
evidence appears in the retrieved set at all (**recall of the gold evidence**, target ≥ 0.9). A
reasoning task cannot cite what retrieval never fetched, so this is the metric that gates
everything downstream.

## Validation

Two separate measurements, and conflating them has wasted a lot of people's time elsewhere:
retrieval recall of gold evidence (this file's concern), and answer quality given correct evidence
(the eval sets' concern). When an answer is bad, the first question is always which of the two
failed.
