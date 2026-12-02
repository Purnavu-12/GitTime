# 0002 — Frontend: UI/UX Research, Design Direction, and Design System

Status: accepted
Date: 2026-12-02
Related: 0001-gittime-blueprint.md, 0003-multi-tenancy.md
Revisit when: we have 10 paying teams, or the architecture map exceeds 7k visible nodes in practice

---

## 1. The problem this note solves

GitTime shows five things that are individually hard to visualise and have never been shown
together: a 100k-commit DAG, a 2k-node dependency graph, a time axis that every view must obey,
machine-generated claims that must carry visible provenance, and uncertainty that must never read
as fact.

Most developer tools fail at exactly one of these and survive. We have to get all five right,
because the product's whole claim is that it makes history *legible*. A beautiful UI over
unciteable claims is worse than no product. So the design direction is derived from the invariants
in `AGENT.md`, not chosen from a moodboard.

---

## 2. Survey: 18 references, what each gets right, what we take

Reviewed honestly, including where each beats anything we plan to build.

### Interaction model and speed

| Reference | What it gets right | What we take | What we reject |
|---|---|---|---|
| **Linear** | Keyboard-first everything; `Cmd+K` as the real navigation; dense lists that still feel calm; filters as removable chips that serialise into the URL; optimistic UI so nothing ever feels like it's loading | The entire interaction skeleton: command palette, chip filters, view switcher, `J/K` navigation, URL-as-state | Its issue-tracker IA — we are not a tracker |
| **Superhuman / Height** | Perceived speed through prefetch-on-hover and instant transitions | Prefetch adjacent commits/symbols on hover; never a spinner where a skeleton will do | Modal-heavy flows |
| **Raycast** | Compact result rows: primary label left, metadata right, action hints on focus | Exact row anatomy for search results and evidence lists | Its window chrome metaphors |
| **Warp / Cursor** | Dark developer aesthetic that stays readable for 8 hours; AI panel docked, not floating | Dark-first palette discipline; docked reasoning panel | Terminal skeuomorphism |

### Information architecture for "explain this thing"

| Reference | What it gets right | What we take |
|---|---|---|
| **Sentry issue detail** | The best case-file layout in the industry: headline, then tags, then a breadcrumb/event timeline, then stack trace, then suspect commit. Progressive depth with the conclusion first | This *is* our Change Detail (P6) template, and the shape of the Decision Detail page |
| **Stripe dashboard** | High data density with strict hierarchy; tables that stay scannable at 40 columns | Table design, evidence tables, numeric alignment, tabular figures |
| **GitHub blame + PR files** | Diff and blame conventions every engineer already has muscle memory for | Diff rendering, split/unified toggle, line anchors. We do not reinvent diffs — we annotate them |
| **Notion** | Comfortable long-form reading | ADR drafts and generated reports read as documents, not dashboard cards |
| **Perplexity** | Inline numbered citation chips; hover reveals the source; the answer is unreadable-as-fact without them | **The single most important borrow.** Our evidence-chip pattern is this, applied to SHAs, PRs, issues, and doc lines |

### Time as a first-class axis

| Reference | What it gets right | What we take |
|---|---|---|
| **Datadog / Grafana** | One global time selector; brush on any panel and every other panel follows; relative + absolute ranges | The global time scrubber and linked brushing contract across P3/P4/P12 |
| **Figma version history** | Scrubbing through document states with a live preview | The replay interaction's feel |
| **Google Maps timeline** | Narrative over a time axis without chart-junk | Era band treatment on the timeline |
| **Cosmograph** | Adaptive timeline binning from milliseconds to years with linked brushing, DuckDB-WASM for in-browser SQL over millions of rows — [genuinely better than what we will build](https://cosmograph.app/library/) | The *ideas*: adaptive binning, cross-filter histograms, in-browser analytical SQL. Not the code — see §3.1 |

### Graph and spatial rendering

| Reference | What it gets right | What we take | What we reject |
|---|---|---|---|
| **GitKraken** | Lane-based commit DAG layout; the left ref rail; colour-per-branch continuity | Lane layout algorithm and ref rail IA for P3 | Its desktop-app density and lack of semantic annotation — the graph shows *what*, never *why* |
| **CodeArchy** | Clustered module map with labelled bounding boxes; category legend with counts; a docked AI narration panel | Cluster-box treatment, legend-as-filter, docked narration for P4 | Static single-snapshot view; we add the time axis |
| **CodeScene** | Hotspot circle-packing and risk colour that managers actually read | Hotspot visual grammar; the honest risk-ramp approach | Nothing — they beat us on analysis maturity today |
| **Sourcetrail** | Focus+context: one node centred, neighbours arranged, everything else dimmed | The "focus a symbol" interaction on the map | Its 2012 visual language |
| **Figma / Observable canvas** | Canvas interaction norms users already know: space-drag pan, `Cmd`-scroll zoom, marquee select, `Shift`-click multi-select | Exactly these bindings. Inventing canvas controls is user-hostile | — |

### Motion and narrative

| Reference | What it gets right | What we take | What we reject |
|---|---|---|---|
| **Arc / Family** | Spring physics that make an interface feel physical rather than animated | Spring tokens, shared-element transitions | Decorative motion |
| **Apple Photos "Memories"** | Scroll-driven narrative that earns emotion from real data | The scroll spine of Symbol Biography | Sentimentality. A function's life story is a technical document, not a highlight reel |
| **Vercel / Geist** | Restrained monochrome with one accent; empty and loading states as designed surfaces, not afterthoughts | Palette discipline; every state designed | Marketing-grade gradients inside the product |

---

## 3. The chosen direction: **a precision instrument, not a dashboard**

One sentence: **Linear's interaction model, Sentry's case-file information architecture, Datadog's
linked time brushing, Perplexity's citation chips, and Figma's canvas norms, rendered in a
restrained dark-first monochrome where the only loud colours carry meaning.**

Four principles, in priority order. When they conflict, the higher one wins.

1. **Evidence is visible or the claim is not shown.** Every generated sentence carries chips.
   Confidence is encoded redundantly — never by colour alone — because a low-confidence inference
   that reads as fact is the failure mode that kills the product.
2. **Time is a global control, not a page.** One scrubber in the app shell. Every view is a
   function of `(repo, time_range, selection, filters)`, and all four live in the URL. Any view a
   user reaches can be pasted into a PR comment and will reproduce exactly.
3. **Colour is reserved for semantics.** Chrome is monochrome. Hue means change-type, risk, or
   recency, and nothing else. A screenshot of our UI should be decodable from the legend alone.
4. **Density with air.** Engineers want information per pixel; they also read this for hours.
   Dense data regions, generous negative space between regions, two user-selectable density modes.

### 3.1 Library decisions (with the licensing landmine)

| Need | Choice | Rationale |
|---|---|---|
| Framework | Next.js App Router + React 19 + TypeScript strict | deep-linkable server-rendered shells, client islands for canvases |
| Styling | Tailwind v4 with OKLCH tokens in an `@theme inline` block, per [shadcn's v4 theming](https://www.shadcndesign.com/blog/how-to-theme-shadcn-ui-with-css-variables) | perceptually uniform lightness makes our risk/recency ramps honest; CSS-first config kills the JS config file |
| Components | shadcn/ui on Radix/Base UI primitives — owned source, not a dependency | we will heavily modify; a black-box component library would block us in week 3 |
| Commit DAG | **custom Canvas2D renderer**, layout computed server-side and cached | 100k+ rows with lane continuity is a bespoke problem; no library does it well |
| Architecture map | **Sigma.js + Graphology** (MIT) | WebGL, built for exactly this, and the [recommendation once you need to go past ~50k nodes](https://redsurgetechnology.com/blog/react-graph-library-guide) |
| ~~Architecture map~~ | ~~Cosmograph~~ — **rejected** | best-in-class, but [CC BY-NC 4.0 with commercial use prohibited absent a perpetual licence](https://cosmograph.app/legal/terms-of-service/). We are a commercial multi-tenant product. Revisit only as a paid licence decision |
| Charts | Visx + hand-rolled SVG for small multiples; Canvas above ~2k points | [SVG's interactive ceiling is around 2k nodes](https://strapi.io/blog/chart-libraries) |
| Motion | **Motion** (`motion/react`, v14 — [formerly Framer Motion](https://github.com/motiondivision/motion/blob/main/packages/framer-motion/README.md)) | layout/shared-element transitions and spring tokens; scroll-driven animation is stable |
| Server state | TanStack Query + SSE for ingestion progress and streamed reasoning | partial data is the normal case during ingest |
| Client state | URL searchParams first, Zustand only for ephemeral canvas state (camera, hover) | shareability is a product requirement |
| Virtualisation | TanStack Virtual | commit lists, evidence tables, blame views |
| Heavy compute | Web Workers (graph layout, similarity, diff tokenisation) | the main thread belongs to 60fps panning |

> Note for the agent: `prior-art/libraries/` holds the long-form evaluation of each. Do not swap
> any of these without a new design note — the commit-DAG renderer and the time-scrubber contract
> are load-bearing.

---

## 4. Design tokens

OKLCH throughout. Dark is the default theme and the one we design in first; light is a first-class
port, not an inversion.

### 4.1 Surfaces (dark)

```css
--surface-0:  oklch(0.145 0.004 265);  /* app background        */
--surface-1:  oklch(0.185 0.005 265);  /* panels, cards         */
--surface-2:  oklch(0.225 0.006 265);  /* raised, popovers      */
--surface-3:  oklch(0.270 0.007 265);  /* hover, selected row   */
--border-subtle: oklch(0.300 0.008 265);
--border-strong: oklch(0.400 0.010 265);
--text-primary:   oklch(0.960 0.003 265);
--text-secondary: oklch(0.730 0.008 265);
--text-tertiary:  oklch(0.560 0.010 265);
```

Depth comes from 1px borders plus a single soft shadow level. No stacked shadows, no glass
blur in data regions — blur over a dense graph is illegible and costs frames.

### 4.2 Semantic colour: the part that is specific to GitTime

**Change classification** (categorical, Okabe-Ito-derived so it survives colour-vision deficiency):

```
feature     oklch(0.72 0.17 150)   green
fix         oklch(0.74 0.15 230)   blue
refactor    oklch(0.76 0.14 300)   violet
perf        oklch(0.82 0.16  85)   amber
infra       oklch(0.70 0.08 220)   slate-blue
docs        oklch(0.78 0.06 180)   teal-grey
dependency  oklch(0.72 0.10  30)   clay
security    oklch(0.68 0.19  25)   red
revert      oklch(0.60 0.02 265)   grey + strikethrough pattern
```

**Recency** — one hue, lightness/chroma ramp. Old changes desaturate toward the surface; recent
ones sit at full chroma. This is why OKLCH matters: in sRGB the same ramp reads as uneven jumps.

**Risk** — sequential single-hue ramp (not red-amber-green; traffic lights lie about ordinality
and fail for ~8% of men). Always paired with the numeric score.

**Confidence — redundantly encoded, mandatory:**

| Confidence | Border | Chip | Label |
|---|---|---|---|
| High (direct evidence) | solid 1px | filled | "stated in #412" |
| Medium (inferred, corroborated) | dashed | outlined | "inferred — 3 sources" |
| Low (timing correlation only) | dotted, 70% opacity | outlined + `~` prefix | "low confidence — timing only" |

A fuzzy issue↔commit link renders dashed on every surface it appears on. This is a system-level
rule, not a per-page choice, and it is enforced by the `<Evidence>` component, not by discipline.

### 4.3 Typography

```
Sans: Geist Sans / Inter var      — UI
Mono: Geist Mono / JetBrains Mono — code, SHAs, paths, all numerics in tables
display-lg 32/38 -0.02em   section 20/28 -0.01em
body      14/22  0         small   13/18 0
micro     11/16  0.01em    code    13/20 (mono, tabular-nums)
```

SHAs always mono, always 7 chars, always copy-on-click. Every number in a table uses
`font-variant-numeric: tabular-nums` so columns align while values stream in.

### 4.4 Space, radius, motion

4px base grid. Radii: `4` controls, `8` cards, `12` panels, `999` chips.

```
duration: instant 90ms · fast 140ms · base 200ms · slow 320ms · replay 600ms+
easing:   standard cubic-bezier(.2,0,0,1) · spring {stiffness 400, damping 32, mass 0.8}
```

Motion rules: feedback under 140ms; layout changes 200ms; nothing decorative exceeds 320ms;
`prefers-reduced-motion` collapses all of it to opacity-only, including the replay (which becomes
a stepper). Graph replay runs on `requestAnimationFrame` outside React — zero re-renders per frame.

---

## 5. App shell

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ ⌘K  org / repo ▾   Timeline  Map  Decisions  Impact  Ask      ◐  ⚙  avatar  │  48px
├──────────────────────────────────────────────────────────────────────────────┤
│ ◀ 2019 ──────────[ Feb 2024 ████████████ Nov 2026 ]──────────── now ▶  ⟳ ▶  │  40px  GLOBAL SCRUBBER
├────────────┬────────────────────────────────────────────┬────────────────────┤
│  CONTEXT   │              PRIMARY CANVAS                │   EVIDENCE /       │
│  RAIL      │                                            │   REASONING        │
│  260px     │              fluid                         │   380px            │
│  collapsible│                                           │   collapsible      │
└────────────┴────────────────────────────────────────────┴────────────────────┘
```

Three panes, stable across every page, so users learn the geography once: **navigate** on the
left, **explore** in the middle, **justify** on the right. The right rail is where every AI claim
and its evidence lives — reasoning is never a floating chat bubble over the data, because the user
needs to read the claim and check the artifact at the same time.

The scrubber is in the shell, above the panes, visually owning everything below it. That's the
whole thesis expressed as layout.

### 5.1 Keyboard map (shipped in v1, not deferred)

```
⌘K palette   ⌘/ shortcuts   G then T/M/D/I/A  goto page
J/K next-prev row   Enter open   Space preview   X multi-select
[ ] shrink/grow time window   ← → step time   ⇧← ⇧→ jump era   P play replay
F focus selected node on map   . explain selected   E cite/open evidence
⌘\ toggle rails   ⌘⇧C copy deep link   ? inline help
```

---

## 6. Page specs

### 6.1 Hero: Symbol Biography · `/r/:o/:r/symbol/:id`

The demo opener and the thing no competitor has. It must be the most crafted page in the product.

```
┌─ sticky header ──────────────────────────────────────────────────────────────┐
│ ƒ  resolveAuthToken()          packages/auth/src/token.ts:88                 │
│ born 2021-03-14 · 7 lives · 23 changes · 9 fixes · 4 authors · ⬤⬤⬤ stability │
│ [Biography] [Diffs] [Callers] [Co-change] [Raw timeline]        ⧉ share  ⇩   │
└──────────────────────────────────────────────────────────────────────────────┘

 ╭─ BIRTH ─────────────────────────────────────────╮  ┌─ EVIDENCE ──────────┐
 │ Created to stop every service re-parsing JWTs   │  │ ① a3f91c2  "extract │
 │ independently after the auth incident of        │  │   token parsing"    │
 │ Mar 2021. ①②③                                    │  │ ② PR #388 (+3 rev) │
 │                                                  │  │ ③ issue #381       │
 │ Driver: issue #381 — "token validation differs  │  │   "token validation │
 │ between gateway and worker" ③                   │  │    differs…"        │
 │ Author: @mira · PR #388 · 3 reviewers           │  │ ─────────────────── │
 │ ⬤ high confidence — stated in the PR body       │  │ ⟡ ask about this    │
 ╰──────────────────────────────────────────────────╯  └─────────────────────┘
 │
 ├─● 2021-06-02  signature changed  +audience param        feature  PR #512
 │  ╰ "multi-tenant rollout needed audience scoping" ①②
 │
 ├─◆ 2021-09-18  bug fix  clock-skew tolerance             fix      PR #640
 │  ╰ fixed a bug introduced by a3f91c2 (SZZ, high confidence)
 │  ╰ ⚠ 3rd fix on this symbol in 6 months → see Hotspot
 │
 ├─◇ 2022-04-01  ~ likely perf work                        perf     c71ab09
 │  ╰ ~ no PR or issue found; inferred from the diff and a benchmark
 │    commit 2 days later. ⬤ low confidence — timing only
 │
 ├─▲ 2023-02-20  extracted  verifySignature() split out    refactor PR #1204
 │  ╰ follows decision "adopt layered auth" → Decision #17
 │
 ╰─● now  stable 14 months · 31 callers · owner @mira (last touch 9mo ago)
            ⚠ bus factor 1
```

Craft details that make it feel alive rather than generated:

- **Scroll-driven spine.** The vertical line draws itself as you scroll (`useScroll` + path length);
  event nodes spring in with a 40ms stagger. Marker glyph encodes event kind: `●` change,
  `◆` fix, `◇` inferred, `▲` structural, `✕` death.
- **Sticky header morph.** The hero header collapses from 140px to 56px on scroll via a shared
  layout transition, keeping the signature and stability dots pinned.
- **Evidence rail couples to scroll.** As an event enters the viewport, the right rail cross-fades
  to that event's evidence. Hovering a chip highlights the corresponding line in the diff; clicking
  opens the artifact in a sheet without leaving the page.
- **Inline diffs are collapsed by default**, expanding in place with a height spring. Only the
  hunks touching this symbol are shown — never the whole commit.
- **Callers sparkline** in the header: a 60px area chart of caller count over time; brushing it
  drives the global scrubber.
- **Low-confidence events are visually quieter** — dotted connector, 70% opacity, `~` prefix,
  and an explicit "what I could not find" line. Honesty rendered as hierarchy.
- **Share card**: `⧉` generates an OG image of the biography spine. This is how the product spreads
  inside a company, so it ships in v1.

### 6.2 Timeline · `/timeline`

Canvas lane graph. Left rail: refs, PRs, issues, authors, labels as collapsible filter trees with
live counts (CodeArchy's legend-as-filter). Centre: lanes with era bands behind them, decision and
release markers in a gutter, and an impact ribbon above showing architectural-impact spikes.
Right rail: selected commit/change summary with evidence.

The key differentiator over GitKraken: an **impact threshold slider**. Drag it and 40k commits
collapse to the 120 that changed the architecture. Rows animate out with a height+opacity spring
rather than snapping, so the user keeps their place.

Virtualised rows, server-computed lanes, `Shift`-click two commits to compare.

### 6.3 Architecture Map · `/map`

Sigma.js WebGL. Modes `System / Flow / Dense / Diff` as a segmented control. Cluster bounding
boxes with labels and counts; legend doubles as a filter; overlay dropdown for churn, ownership,
co-change ghosts (dashed curves), coverage, blast radius.

Focus+context from Sourcetrail: select a node, neighbours arrange radially, everything else drops
to 15% opacity over 200ms. `F` to focus, `Esc` to release.

Replay: scrubber plus `P`. Nodes fade in at birth, drift as coupling changes, pulse on churn, fade
out at death. Edge bundling on at >800 edges. Below the canvas, an adaptive-binned commit histogram
(the good idea borrowed from Cosmograph) for cross-filtering by period.

**Mandatory accessible twin:** a `View as table` toggle rendering nodes, categories, degree, churn,
and owner as a sortable virtualised table, because WebGL and Canvas expose nothing to assistive
tech. Full keyboard graph traversal (arrows walk edges by weight) ships with it.

### 6.4 Change Detail · `/change/:id` — Sentry's case file

Headline (generated, cited) → status strip (classification, impact, files, symbols, reviewers,
time-to-merge) → **Problem** quoted from the issue → **Discussion digest** with rejected
alternatives pulled from the review thread → **What it actually did** structurally → annotated
diff → **Consequences** (follow-up fixes, revert, perf effects) → docs changed, or a red
"no documentation changed" banner that links to drafting an ADR.

### 6.5 Decision Ledger · `/decisions`

Table with two tabs. The Undocumented tab is the money view: ranked by
`impact × (1 − coverage)`, each row expanding into a card with what appears to have been decided,
when, by whom, the evidence, and **Draft ADR** → a Notion-grade document editor pre-filled with
cited content, exportable as a PR against the user's repo.

### 6.6 Blast Radius · `/impact`

Left: seed picker (file, symbol, module, open PR, or pasted diff). Centre: split view — ranked
risk table on top, graph projection below, linked by hover. Right: the weight panel with four
sliders, live-recomputing, plus a "why these weights" link into `math/blast-radius.md`.

Every row self-explains: `imports AuthService · 2 hops` versus
`changed together in 23 of your last 31 PRs · lift 9.4`. Output actions: copy review checklist,
suggested reviewers, tests to run.

### 6.7 Ask · `/ask`

Not a chatbot window — a research surface. Answer streams token-by-token with citation chips
materialising as they resolve; below it, `What I could not find`; beside it, the evidence rail with
every source. Pivot chips jump into Timeline/Map/Ledger with filters pre-applied. Saved queries
become team memory.

### 6.8 Remaining pages

Dashboard (era strip + hotspots + undocumented counter as a hero stat), Compare (two-column
architecture diff with a generated narrative between them), File Detail (blame where each line
links to its *originating issue*), People (knowledge map + bus-factor warnings), Reports
(document-grade), Settings, Ingest Monitor (per-engine progress with partial-availability
notices), Agent Workbench (renders `AGENT.md` / `design-notes/` / `memory/` and flags doc-vs-graph
drift).

---

## 7. States, which are designed surfaces here

- **Skeletons mirror final layout** so nothing reflows when data lands. No spinners above 200ms.
- **Partial data is normal.** During ingest, pages render what exists with a persistent banner:
  `Embeddings 62% — semantic search incomplete`. Each panel declares its own readiness.
- **Empty states teach.** "No undocumented decisions found" explains the detection criteria and
  links to the math, instead of showing a shrug illustration.
- **Errors are per-engine and retryable.** Issue-API failure must not blank the timeline.
- **Streaming reasoning** shows the retrieval step list before the prose, so a 6-second answer
  feels like work rather than a hang.

### 7.1 The no-key state (added by `0007`)

Since the user supplies their own API key, **a large share of sessions will have no key**, and that
is a first-class state rather than an error. Without a key, everything derived from git and code
structure still works: Timeline, Architecture Map, Blast Radius, hotspots, ownership, co-change,
blame, the commit graph, the Decision Ledger's *ranking*. Only generated prose is absent.

Treatment:

- Pages render fully. No disabled overlays, no greyed-out regions, no "unavailable" page states.
- Where a rationale would appear, a quiet inline affordance sits in its place — the same height as
  the rationale block, so nothing reflows when a key is added: *"Add a model key to see the
  reasoning behind this. Everything above is computed from the repository itself."*
- The evidence rail still populates. Evidence is retrieved, not generated, so a user with no key
  can read the PR, the issue, and the diff that *would have been* cited. This is the detail that
  keeps the no-key experience feeling like a product rather than a paywall.
- Semantic search degrades to BM25-only (`math/retrieval-ranking.md`), labelled as keyword search.
- Showcase repos are fully pre-analysed, so the no-key visitor can still read complete generated
  biographies on a repo they recognise. That is the conversion path.

**Key entry UX:** provider picker, paste field that never echoes back a stored value, validation
before saving, session-only as the default with stored as an explained opt-in, and the
public-corpus sharing disclosure as a first-run screen with a working opt-out. A stored key shows
provider, last four characters, creation date, and a usage audit log — never the key.

## 8. Performance budgets (CI-enforced)

| Metric | Budget |
|---|---|
| Shell TTI (cached repo) | < 1.2s |
| Timeline first paint, 100k commits | < 800ms (windowed) |
| Pan/zoom, both canvases | 60fps sustained; no frame > 25ms |
| Map interaction ceiling | 5k nodes / 15k edges before LOD kicks in |
| React re-renders during pan | **zero** |
| Route JS, p95 | < 180KB gzip |
| Streamed answer, first token | < 1.5s |

LOD strategy above the ceiling: collapse to module nodes, drop labels, bundle edges, and say so
in the UI rather than silently degrading.

## 9. Accessibility (non-negotiable, and a competitive edge)

Every visualization has a table twin. Full keyboard operation of both canvases. WCAG 2.2 AA
contrast on all text and 3:1 on meaningful graphics. No information by colour alone — hence the
pattern/weight/label redundancy in §4.2. `prefers-reduced-motion` honoured including replay.
Live regions announce streamed answers. Focus never trapped in a canvas.

## 10. Design ops

Storybook for every component with all states including low-confidence variants. Playwright visual
regression on 12 canonical screens, light and dark, both density modes. Tokens defined once in CSS
and consumed by Figma via the shadcn kit, not maintained twice. A `design-lint` check fails the
build on raw hex values, non-token spacing, and un-tokenised durations.

## 11. Rejected directions, recorded

- **Light-first.** Dark-first is right for a tool used over long sessions on graph-dense screens;
  light ships as an equal port rather than the design origin.
- **3D graph.** Depth looks impressive in a demo and costs comprehension plus occlusion handling.
  2D with focus+context beats it for actually answering question 4.
- **Chat-first UI.** Puts the generated text above the evidence. Inverts our priority ordering.
- **One mega-canvas with everything overlaid.** Tempting and unreadable. Separate pages sharing one
  time axis gives the same coherence with far less cognitive load.
- **Glassmorphism / gradient chrome.** Costs frames, hurts contrast, dates in 18 months.
