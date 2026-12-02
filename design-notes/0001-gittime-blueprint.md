# 0001 — GitTime Blueprint: Product Surface, Architecture, and Context Template

Status: accepted (founding questions answered — see §9)
Date: 2026-12-02
Author: Kiro (with Purnavu)
Supersedes: nothing
Related: 0002-frontend-design-system.md, 0003-multi-tenancy.md
Revisit when: P0 ingestion lands and real timings contradict §7's phasing

---

## 1. What GitTime actually is

A repository, read as a **current state**, tells you *what* the code does. GitTime reads the
repository as a **record of decisions** and tells you *why* it is shaped that way.

The product is a reasoning engine over five fused evidence streams:

| Stream | Source | What it contributes |
|---|---|---|
| Git archaeology | commit graph, diffs, blame, renames, reverts, tags | when + who + literal change |
| Code structure | tree-sitter ASTs per commit → symbols, imports, calls | what the change *meant* structurally |
| Issue / PR tracker | GitHub issues, PRs, reviews, comments, labels | the stated problem and the argument |
| Documentation | README, ADRs, CHANGELOG, wiki, docstrings | the declared intent |
| LLM reasoning | retrieval-augmented synthesis over the above | the narrative that ties them together |

### 1.1 The five canonical questions

These are not features; they are the product's test suite. Every page exists to answer at least one.

1. **Why was this function created?** → Symbol Biography
2. **What problem did this commit solve?** → Change Detail
3. **What changed after this architecture decision?** → Decision Ledger + Compare Snapshots
4. **Which files are likely affected if I modify this service?** → Blast Radius
5. **Which decisions were made but never documented?** → Undocumented Decision Detector

### 1.2 The non-negotiable invariant: evidence-linked claims

Every sentence GitTime generates must carry citations to primary artifacts — commit SHAs, PR
numbers, issue numbers, diff hunk ranges, doc file + line ranges. A claim with no citation is a
bug, not a feature. If the evidence is thin, the UI must say *"low confidence — inferred from
timing correlation only"* rather than assert.

This single rule is the difference between a tool engineers trust and a plausible-sounding toy.
It constrains the architecture: retrieval must return provenance, prompts must demand structured
citations, and a verification pass must reject uncited spans before they reach the UI.

---

## 2. Domain model

The schema is the real product. Everything else is a view over it.

### 2.1 Primary (ingested) entities

```
Repo(id, host, owner, name, default_branch, languages, first_commit_at, last_ingest_at)
Ref(repo, name, kind=branch|tag, head_sha)
Commit(sha, repo, parents[], author_id, committer_id, authored_at, committed_at,
        subject, body, is_merge, is_revert_of, tree_sha)
Actor(id, name, emails[], github_login, aliases[])          # identity coalescing matters
FileVersion(repo, path, commit_sha, blob_sha, mode, status=A|M|D|R, prev_path, similarity)
Hunk(file_version_id, old_start, old_lines, new_start, new_lines, patch_text)
Symbol(id, repo, kind=function|class|method|module|type, name, qualified_name, lang)
SymbolVersion(symbol_id, commit_sha, path, start_line, end_line, signature_hash,
               body_hash, doc_text, parent_symbol_id)
DependencyEdge(repo, commit_sha, from_symbol, to_symbol, kind=import|call|type|inherit, weight)
Issue(repo, number, title, body, state, labels[], created_at, closed_at, author_id)
PullRequest(repo, number, title, body, state, merged_sha, head, base, commits[],
             linked_issues[], created_at, merged_at)
Comment(parent_kind, parent_id, author_id, body, created_at, in_reply_to, file, line)
Doc(repo, path, kind=readme|adr|changelog|wiki|guide|other)
DocVersion(doc_id, commit_sha, blob_sha, headings[], text)
Release(repo, tag, commit_sha, published_at, notes)
```

### 2.2 Derived (computed) entities — the value layer

```
Change(id, repo)                 # semantic unit of work: 1 PR, or a commit cluster if no PR
    commits[], prs[], issues[], touched_symbols[], touched_docs[]
    classification = feature|fix|refactor|perf|infra|docs|revert|dependency|security
    architectural_impact ∈ [0,1]
    stated_problem, stated_solution              # extracted, cited
    rationale_id

Rationale(id, subject_kind, subject_id, claim_text, confidence ∈ [0,1],
           evidence[] -> {kind, ref, locator, excerpt}, model, prompt_version, generated_at)
    # IMMUTABLE + CACHED. Keyed by hash(evidence_set + prompt_version + model).
    # Reproducibility is a hard requirement: same evidence ⇒ same cached answer.

Decision(id, repo, title, kind=explicit|inferred,
          decided_at, decided_by[], enacted_by_changes[],
          adr_doc_id?,                                    # null ⇒ undocumented
          documentation_coverage ∈ [0,1],
          consequences[] -> {change_id, observed_effect},
          alternatives_considered[],                      # mined from PR review threads
          reversal?)                                      # if later undone, link the revert

CoChangeEdge(repo, a, b, support, confidence, lift, decayed_weight)   # logical coupling
Hotspot(repo, path|symbol, churn, complexity, fix_density, owners[], risk)
Ownership(repo, path, actor, lines_attributed, decayed_knowledge, last_touch)
BugLink(fix_commit, introducing_commit, lines, method=szz|explicit|fuzzy, confidence)
BlastRadius(repo, seed[], horizon, nodes[] -> {ref, static_score, historical_score,
             test_coverage, combined_risk, path_of_influence[]})
Era(repo, from_at, to_at, label, summary, dominant_themes[], key_changes[])
    # "The Monolith Years", "Post-v2 TypeScript migration" — the narrative spine of the timeline
```

Two derived things carry most of the magic:

- **`CoChangeEdge`** captures *logical* coupling that no static analyser can see. If
  `payments/stripe.go` and `docs/webhooks.md` change together 41 times with lift 12.3, they are
  coupled, whatever the import graph says.
- **`Decision` with `kind=inferred`** is what makes question 5 answerable at all.

---

## 3. Analysis engines

Eight engines, each independently testable, each writing only derived tables.

### E1. Git archaeologist
Walks the commit DAG with `libgit2`/`pygit2` (not shelling out to `git` per commit — that is the
#1 ingestion performance trap). Produces: commit graph with topological + chronological order,
rename chains via similarity index, revert detection (`Revert "..."` subjects + inverse-patch
matching), churn per file per window, author identity coalescing (email/name/login clustering).

### E2. Symbol tracker
Parses each changed file at each commit with tree-sitter → `SymbolVersion` rows. The hard part is
**symbol identity across time**: a function renamed and moved must stay the *same* `Symbol`, or
every biography breaks at the first refactor. Matching cascade, highest confidence first:

1. same `qualified_name` + same path → same symbol
2. same `body_hash`, path within rename chain → same symbol (pure move)
3. same `signature_hash` + name similarity ≥ 0.8 → same symbol (rename)
4. body similarity (token-shingle Jaccard ≥ 0.6) + co-located in same hunk → same symbol (rewrite)
5. otherwise → new symbol, with a `derived_from` soft link

To keep cost sane, parse only files touched by the commit and cache ASTs by `blob_sha`.

### E3. Issue/PR linker
Explicit links first (`#123`, `fixes #123`, PR merge commits, GitHub's own cross-references), then
fuzzy linking for the long tail: same author + within 72h + cosine similarity of commit subject vs
issue title above threshold ⇒ candidate link at reduced confidence. Fuzzy links are always rendered
as dashed/greyed in the UI, never as fact.

### E4. Doc & ADR mapper
Classifies docs, tracks heading-level versions, and correlates doc edits with code changes in the
same `Change` or within a configurable window. Yields `documentation_coverage` per decision.

### E5. Dependency graph builder
Import/call/type edges per snapshot. Stores **snapshots at milestones** (releases, every N commits,
plus user-pinned dates) rather than every commit — full graph per commit is wasteful and nobody
needs that resolution. Between snapshots, edges are reconstructed incrementally from diffs.

### E6. Bug provenance (SZZ)
For each fix commit, blame the lines it removed/modified → candidate introducing commits, filtered
by "committed before the bug report" and excluding whitespace/format-only commits. Feeds
`fix_density` for hotspots and "this function has been patched 9 times" in biographies.

### E7. Semantic index
Hybrid retrieval: BM25 (Postgres FTS) + dense vectors (pgvector). Chunk strategy per source kind —
commit messages whole, PR/issue threads per comment, docs per heading section, symbols per
docstring + signature. Fuse rankings with Reciprocal Rank Fusion. Every chunk keeps a hard
provenance pointer so retrieval output is citable by construction.

### E8. Reasoning layer
Not one prompt — a small set of **typed tasks**, each with its own retrieval recipe, JSON output
schema, and eval set:

| Task | Retrieval recipe | Output schema |
|---|---|---|
| `explain_symbol_origin` | birth commit + its PR/issues + sibling changes + docs at that time | `{claim, drivers[], evidence[], confidence}` |
| `explain_change` | commit + PR body + review thread + linked issues + diff summary | `{problem, solution, tradeoffs[], evidence[]}` |
| `summarize_era` | sampled changes in window + release notes + doc diffs | `{label, summary, themes[], key_changes[]}` |
| `infer_decision` | high-impact change cluster + review threads + ADR search miss | `{title, alternatives[], rationale, coverage, evidence[]}` |
| `assess_blast_radius` | static neighbours + co-change neighbours + test map | `{ranked_nodes[], reasoning, blind_spots[]}` |
| `answer_archaeology_query` | hybrid retrieval over all streams | `{answer, citations[], confidence, what_i_could_not_find}` |

`what_i_could_not_find` is a required field. Making absence explicit is how the system stays honest.

**Cost + determinism:** all rationales cached by evidence hash; expensive tasks run in background
jobs at ingest, not on page view; a cheap model does classification/extraction and an expensive one
only final synthesis.

---

## 4. Product surface — every page

Routes assume `/r/:owner/:repo/...`.

### P0 — Landing & Ingest · `/`
Two inputs: a GitHub URL and a model API key (`0007`). Below them, fully pre-analysed showcase
repos reachable with **no key at all**, so a first-time visitor sees the payoff before handing over
a credential — under BYOK these carry far more weight than they would otherwise.
On submit: repo size check against the `0007` caps → **honest time estimate** → job created.
Key entry is also where the public-corpus sharing disclosure appears.

### P1 — Ingestion Monitor · `/r/:owner/:repo/ingest`
Per-engine progress (clone, commit walk, parse, issues, embeddings, rationales) with counts and
partial-availability notices: the Timeline becomes usable as soon as E1 finishes, long before
embeddings complete. Failures are per-engine and retryable, never all-or-nothing.

### P2 — Repo Dashboard · `/r/:owner/:repo`
The answer to "what am I looking at?" in 30 seconds.
Panels: generated repo thesis (3 sentences, cited) · era strip (clickable narrative spine) ·
hotspot top-10 · architecture thumbnail · ownership/bus-factor warning · undocumented-decision
count as a prominent counter · recent significant changes.

### P3 — Timeline / Commit Graph · `/r/:owner/:repo/timeline`
The GitKraken-style lane graph, but **annotated with meaning**. Left rail: refs, PRs, issues,
tags, authors, filters. Centre: canvas-rendered commit graph with lanes, overlaid with era bands
and markers for decisions, reverts, releases, and architectural-impact spikes. Right rail: selected
commit detail. Bottom: the **time scrubber** that every other page listens to.

Interactions: filter by path/symbol/author/label · "show only architecturally significant commits"
(impact threshold slider) · select two commits → Compare · right-click a commit → "explain this".

Performance: virtualised rows, canvas not DOM, lane layout computed server-side once and cached.
Target 100k+ commits scrolling at 60fps.

### P4 — Architecture Map · `/r/:owner/:repo/map`
The CodeArchy-style force/clustered graph of modules and symbols — with a time axis.
Modes: `System` (module clusters), `Flow` (call/data direction), `Dense` (all symbols),
`Diff` (A vs B, nodes coloured added/removed/changed/moved).
Node colour = category, size = churn or complexity, edge weight = dependency strength.
Overlays: churn heat · ownership · co-change ghost edges (dashed, non-static coupling) ·
test coverage · blast-radius projection.
Side panel: filter by module, selection details, "explain this cluster".
**Replay** is the signature interaction: press play and watch the architecture grow, split, and
get refactored. Export SVG/PNG.

### P5 — Symbol Biography · `/r/:owner/:repo/symbol/:id` — *question 1*
The flagship page. A vertical life story of one function/class:

- **Birth card**: first commit, author, originating issue/PR, the quoted problem statement, and the
  cited rationale for why it was created.
- **Life events**: each `SymbolVersion` as an event — signature changes, bug fixes (with the bug it
  fixed), perf work, extractions, callers gained/lost — with inline diffs.
- **Death/rename**: if gone, where it went and why.
- **Relationships over time**: callers/callees sparkline, co-changing files.
- **Stability score**: how often it churns, how many fixes landed on it, how many people touched it.
- **Open questions**: things GitTime inferred with low confidence, surfaced for a human to confirm.

### P6 — Change Detail · `/r/:owner/:repo/change/:id` — *question 2*
A `Change` (PR or commit cluster) as a case file: stated problem (quoted from issue) → discussion
digest, including **alternatives rejected in review** → what the diff actually did, structurally
(symbols added/removed/moved, deps added/dropped) → consequences (follow-up fixes, reverts,
performance effects noted in later commits) → docs that changed, or a warning that none did.

### P7 — Decision Ledger · `/r/:owner/:repo/decisions` — *questions 3 & 5*
Two tabs, one table.
`Documented` — decisions with an ADR/doc, each linked to the changes that enacted it.
`Undocumented` — inferred decisions ranked by `architectural_impact × (1 − documentation_coverage)`,
each with: what appears to have been decided, when, by whom, the evidence, and a one-click
**"Draft an ADR"** that produces a Markdown file ready to commit.
This is the page that turns GitTime from an explorer into something a team runs quarterly.

### P8 — Decision Detail · `/r/:owner/:repo/decisions/:id`
Before/after architecture diff, the enacting changes, the consequence trail, the reversal if any,
and the review-thread excerpts that constitute the argument.

### P9 — Blast Radius · `/r/:owner/:repo/impact` — *question 4*
Select a seed (file, symbol, module, or a staged diff / open PR). Returns a ranked table and a
graph projection:

```
combined_risk = w_s·static_reachability(decay^hops)
              + w_h·historical_cochange(lift, recency-decayed)
              + w_f·fix_density
              − w_t·test_coverage
```

Each row explains *why* it is at risk ("imports `AuthService` 2 hops away" vs "changed together
in 23 of your last 31 PRs"). Weights are visible and tunable, defaults calibrated on repos with
known incident history. Outputs: review checklist, suggested reviewers (by decayed ownership),
tests to run.

### P10 — File / Module Detail · `/r/:owner/:repo/path/*`
Line-level history (`git log -L` semantics), per-line blame with the *originating issue* rather than
just the commit, churn and complexity trend, owners, co-change partners, and the symbols defined
here with links to their biographies.

### P11 — Archaeology Search · `/r/:owner/:repo/ask`
Conversational, cited, scoped. "Why do we still support Node 14?" → answer with citations, a
confidence band, an explicit "could not find" list, and chips to pivot into Timeline/Map/Ledger.
Saved queries become a team's institutional memory.

### P12 — Compare Snapshots · `/r/:owner/:repo/compare?a=…&b=…` — *question 3*
Two points in time: architecture diff, dependency churn, module births/deaths, team shift, and a
generated narrative of what happened between them. The "what changed after the decision" view.

### P13 — People & Ownership · `/r/:owner/:repo/people`
Knowledge map, bus-factor risk per module, onboarding suggestions, knowledge-transfer gaps
(areas whose only expert stopped committing 8 months ago).

### P14 — Reports & Export · `/r/:owner/:repo/reports`
Generated artifacts: onboarding brief for a new hire, ADR drafts, architecture decision digest,
release-notes-with-rationale, module deep-dives. Markdown / PDF / commit-as-PR.

### P15 — Settings · `/r/:owner/:repo/settings`
**Model API key** (per `0007`: provider, last four characters, session-only vs stored, usage audit
log, revoke), public-corpus sharing opt-out, re-ingest and incremental sync, language/path
include-exclude (vendored dirs ruin hotspot stats), issue-tracker choice (GitHub in v1),
risk-weight tuning per `math/blast-radius.md`, data retention and deletion.

### P16 — Agent Workbench · `/r/:owner/:repo/agent`
The meta page, and the bridge to §5: renders the repo's `AGENT.md`, `design-notes/`, `prior-art/`,
`math/`, and `memory/` as first-class context, shows which of GitTime's inferred decisions are
already captured in `design-notes/`, and flags drift between `AGENT.md`'s claimed architecture and
the dependency graph's actual architecture. **Documentation drift detection falls out of the
existing engines for free** — if the doc says "the parser never imports the API layer" and
`DependencyEdge` says otherwise, that is a finding.

---

## 5. Templating the project: the context scaffold

The requested files are not documentation decoration. For a project whose entire thesis is *"the
reasoning behind code should be recoverable"*, failing to record our own reasoning would be
self-refuting. So the scaffold is both working infrastructure and the dogfooding corpus: GitTime's
own repo becomes test fixture #1 for the Decision Ledger and drift detection.

### 5.1 Layout

```
GitTime/
├── AGENT.md                     # tracked. conventions, architecture, how-to. THE entry point.
├── AGENT.local.md               # gitignored. personal overrides.
├── AGENT.local.example.md       # tracked. template for the above.
├── IDENTITY.md                  # tracked. agent persona ("The Archaeologist").
├── USER.md                      # gitignored. + USER.example.md tracked.
├── design-notes/                # tracked. reasoning BEFORE big changes.
│   ├── README.md                # index + the NNNN-slug convention
│   ├── _template.md
│   └── 0001-gittime-blueprint.md
├── prior-art/                   # tracked. competitor/library research.
│   ├── README.md                # comparison matrix
│   ├── tools/                   # gitkraken.md, codearchy.md, codescene.md, sourcegraph.md …
│   ├── libraries/               # tree-sitter.md, pygit2.md, pgvector.md, sigmajs.md …
│   └── papers/                  # szz.md, cochange-coupling.md, code-ownership.md …
├── math/                        # tracked. derivations, calibration, algorithm notes.
│   ├── README.md
│   ├── cochange-coupling.md     # support/confidence/lift/PMI, recency decay
│   ├── blast-radius.md          # propagation + weight calibration
│   ├── symbol-identity.md       # similarity thresholds, precision/recall tradeoff
│   ├── hotspot-risk.md          # churn × complexity × fix-density normalisation
│   └── retrieval-ranking.md     # RRF fusion, chunking, token budget allocation
├── memory/                      # mostly gitignored. running session/task state.
│   ├── README.md                # tracked. the rules.
│   ├── state.md                 # tracked. current milestone, in-flight work, blockers.
│   ├── sessions/                # gitignored. YYYY-MM-DD-slug.md append-only logs.
│   └── decisions-pending.md     # tracked. things decided in chat, not yet in design-notes.
└── .kiro/steering/context.md    # tracked. makes Kiro load AGENT.md every session.
```

### 5.2 What each file carries, for *this* project

**`AGENT.md`** — the contract. Max ~300 lines; if it grows past that, the overflow belongs in
`design-notes/`. Sections:
- One-paragraph product thesis and the five canonical questions.
- Architecture map in prose + the engine list E1–E8 with their owning directories.
- **Invariants** — the rules a change may not violate: every generated claim carries citations;
  rationales are cached by evidence hash and immutable; engines write only derived tables and never
  mutate ingested ones; ingestion is incremental and resumable; no network calls in unit tests.
- Commands: `dev`, `ingest <url>`, `test`, `test:evals`, `lint`, `migrate`, `reindex`.
- Conventions: naming, error handling, where a new engine goes, how to add a reasoning task
  (schema + retrieval recipe + eval set — all three, or the PR is incomplete).
- How-to recipes: add a language, add a tracker integration, add a page, debug slow ingestion.
- A **"do not"** list: do not parse every file at every commit; do not store a dependency graph per
  commit; do not let an LLM touch raw diffs without a structural summary; do not ship a reasoning
  task without evals.

**`AGENT.local.md`** (gitignored) — personal API keys *referenced by env var name, never pasted*,
local model preferences, scratch repo paths, "currently debugging" notes, personal shortcuts.
Tracked twin `AGENT.local.example.md` documents the available knobs.

**`design-notes/`** — written *before* building anything non-trivial. Template:
`Problem · Constraints · Options (≥2, with tradeoffs) · Decision · Rejected alternatives and why ·
Open questions · Revisit-when trigger`. Expected early notes: `0002-symbol-identity`,
`0003-blast-radius-scoring`, `0004-graph-storage-postgres-vs-neo4j`, `0005-snapshot-cadence`,
`0006-llm-cost-model`, `0007-timeline-rendering`, `0008-evidence-citation-format`.
The "Revisit-when" line is what stops these from rotting into archaeology themselves.

**`prior-art/`** — directly load-bearing here, because GitTime overlaps many existing tools and the
differentiator must be stated precisely. Each entry: what it does, what it does *better than us*,
what it refuses to do, what we borrow, licence posture. Initial set:
GitKraken (lane layout, ref rail — our visual baseline for P3) ·
CodeArchy (clustered module map, AI-analyse panel — baseline for P4) ·
CodeScene (hotspots, co-change, bus factor — closest competitor on analysis; they do not do
rationale reconstruction) · Sourcegraph/Cody (code search at scale) · git-of-theseus and Hercules
(history analytics) · Gource (replay aesthetics) · Sourcetrail and CodeSee (dependency maps) ·
Swimm and ADR-tools (decision capture) · Aider's repo-map (token-efficient code context) ·
tree-sitter, pygit2, pgvector, sigma.js/Cosmograph, DuckDB.
Plus the papers: SZZ and its refinements, logical/evolutionary coupling, code ownership vs defects,
change-impact prediction. `prior-art/README.md` holds the honest matrix, including rows where a
competitor wins.

**`math/`** — every scoring formula gets a derivation, its assumptions, its failure modes, and the
dataset it was calibrated on. A risk score nobody can derive is a number nobody will trust, and the
blast-radius page lives or dies on trust.

**`memory/`** — the anti-amnesia layer. `state.md` is the single source of "where are we" (current
milestone, in-flight branches, blockers, next three actions) and is updated at the end of every
working session. `sessions/` is append-only narrative, compacted into `state.md` when it exceeds
~500 lines. `decisions-pending.md` catches decisions made in conversation that have not yet been
promoted to a design note — the exact leak GitTime exists to detect, which makes it a fair test of
whether our own detector works.

**`IDENTITY.md`** — persona as behavioural spec, not flavour text. *The Archaeologist*: leads with
evidence, cites by default, distinguishes "the commit says" / "the diff shows" / "I infer",
quantifies confidence, states what it could not find, refuses to narrativise beyond the record,
prefers "no evidence either way" over a satisfying story. Includes the refusal rule: never
fabricate a commit SHA, issue number, or quotation.

**`USER.md`** — preferences: depth of explanation, how much to ask before acting, stack and tooling
preferences, review/commit conventions, timezone and working hours, communication style.
Tracked as `USER.example.md`; the real one is gitignored.

**`.kiro/steering/context.md`** — small tracked file that references `AGENT.md`, `IDENTITY.md`,
`USER.md`, and `memory/state.md` via `#[[file:...]]` includes, so the whole context loads
automatically in every Kiro session instead of depending on anyone remembering to mention it.

### 5.3 Keeping the scaffold honest

Documentation that drifts is worse than none, so the conventions need enforcement:
- `scripts/context-lint` in CI: `AGENT.md` commands actually exist in `package.json`/`Makefile`;
  every `design-notes/NNNN-*` is linked from the index; no design note has been in `draft` for
  >60 days; `memory/state.md` was touched in the last 14 days of commits.
- PR template asks: *does this change invalidate anything in `AGENT.md` or a design note?*
- Once P16 works, point GitTime at GitTime and let the drift detector grade us.

---

## 6. Recommended stack

| Layer | Choice | Why |
|---|---|---|
| Web | Next.js + TypeScript, Tailwind, TanStack Query | routing/SSR for deep links to any commit/symbol |
| Graph render | Canvas2D for the commit lanes, WebGL (sigma.js / Cosmograph) for the architecture map | DOM/SVG dies past ~2k nodes; both reference screenshots are 1k+ node views |
| API | FastAPI (Python) | analysis and API share the domain model; avoids a serialisation seam |
| Analysis | pygit2, tree-sitter, igraph/networkx, numpy/scipy | in-process libgit2 is an order of magnitude faster than shelling out |
| Jobs | Redis + RQ (Celery if fan-out grows) | ingestion is long, resumable, per-engine |
| Store | Postgres + pgvector; DuckDB/Parquet for the commit×file analytics | one store until traversals prove it insufficient |
| Graph DB | **deferred** | recursive CTEs cover ≤6-hop traversals; revisit per `design-notes/0004` |
| LLM | provider-agnostic gateway, JSON-schema structured output, evidence-hash cache | determinism and cost control are product requirements, not optimisations |

---

## 7. Phasing

| Phase | Ships | Proves |
|---|---|---|
| **P0** Foundations | ingest, commit graph, Timeline (P3), Change Detail (P6) | we can chew a 50k-commit repo |
| **P1** Symbols | symbol tracker, Biography (P5), File Detail (P10) | identity-across-time works — the riskiest engine |
| **P2** Structure | dependency graph, Architecture Map (P4), Blast Radius (P9) | the visualization is genuinely useful |
| **P3** Decisions | Decision Ledger (P7/P8), undocumented detection, ADR drafting | the differentiator vs every existing tool |
| **P4** Narrative | eras, Replay, Compare (P12), Dashboard (P2) | the "time machine" feeling |
| **P5** Team | People (P13), Reports (P14), Agent Workbench (P16) | it survives contact with a real team |

Build order is deliberately riskiest-first within each phase: symbol identity before biography UI,
scoring calibration before the blast-radius page.

---

## 8. Risks

| Risk | Mitigation |
|---|---|
| Ingestion time on large repos | incremental + resumable; snapshot cadence, not per-commit; progressive page availability |
| GitHub API rate limits | aggressive caching, conditional requests, GraphQL batching, backoff, partial-data UI |
| ~~LLM cost per repo~~ | **removed by `0007`** — the user supplies their own API key, so inference cost is theirs. Replaced by the risk below |
| User API key custody | envelope encryption with a per-user DEK, redacted key type so it cannot reach a log, provider endpoint allowlist (no user-supplied base URLs), write-only from the client, one-click revoke → `0007` |
| Degraded no-key experience | every git- and structure-derived feature works without a key; only generated prose is absent, and that state is designed rather than an error → `0007` §Consequences |
| Hallucinated history | citation-or-nothing invariant, verification pass, confidence bands, eval sets per reasoning task |
| Private repo data handling | scoped tokens, encryption at rest, no training on customer data, hard delete, optional self-host and local models |
| Monorepo scale | path include/exclude, per-subtree ingestion |
| Language coverage | tree-sitter grammars tiered: tier-1 full symbols + deps, tier-2 symbols only, tier-3 git-only |
| Fuzzy links read as fact | visual distinction is mandatory in the design system, not a per-page decision |
| Scoring nobody trusts | `math/` derivations + visible, tunable weights + per-row explanations |

---

## 9. Founding questions — answered 2026-12-02

| Question | Answer | Consequence |
|---|---|---|
| Scope | **Real multi-tenant product** | RLS and `org_id` from the first migration; GitHub App not PATs; per-org budget caps and deletion guarantees → `0003-multi-tenancy.md` |
| Trackers | **GitHub only in v1** | E3 ships one adapter behind a tracker interface; GitLab/Jira/Linear are later adapters, not a rewrite |
| Tier-1 languages | **TypeScript/JavaScript + Python** | E2 ships 2 grammars with full symbol + dependency extraction; everything else is tier-2 (symbols only) or tier-3 (git-only), declared explicitly in the UI |
| Models | **Hosted API**, zero-retention providers only | secret scrubbing before egress, minimised payloads, per-org rationale cache, prompt-injection fencing → `0003` §4 |
| Hero page | **Symbol Biography** | it is the page no competitor has, so it gets the most design craft and it gates on E2 being correct → `0002` §6.1 |

Two knock-on decisions from the frontend work (see `0002`): Cosmograph is rejected on licence
grounds despite being the best fit, and every visualization must ship an accessible table twin
because Canvas and WebGL expose nothing to assistive technology.

Remaining open items are tracked in `memory/decisions-pending.md`, not here.
