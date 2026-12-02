# UI/UX reference survey

Summary table. The full reasoning, including what we reject from each, is in
`design-notes/0002-frontend-design-system.md` §2.

Last reviewed: 2026-12-02

| # | Reference | Category | Primary borrow | Lands in |
|---|---|---|---|---|
| 1 | Linear | interaction model | keyboard-first nav, `⌘K`, chip filters serialised to URL, optimistic UI | app shell, all list views |
| 2 | Sentry (issue detail) | information architecture | the case-file layout: conclusion first, then evidence, then raw depth | Change Detail, Decision Detail |
| 3 | Perplexity | citations | inline numbered citation chips with hover-to-source | `<Evidence>` component, Ask, every generated claim |
| 4 | Datadog / Grafana | time | one global time selector, brush on any panel propagates to all | global scrubber, linked brushing contract |
| 5 | GitKraken | graph layout | lane-based commit DAG, left ref rail, colour-per-branch continuity | Timeline |
| 6 | CodeArchy | graph IA | labelled cluster boxes, legend-as-filter with counts, docked AI narration | Architecture Map |
| 7 | CodeScene | analysis viz | hotspot visual grammar, honest ordinal risk ramps | Dashboard, hotspots |
| 8 | Sourcetrail | focus+context | centre one node, arrange neighbours, dim the rest | Map focus mode (`F`) |
| 9 | Figma (canvas) | canvas norms | space-drag pan, `⌘`-scroll zoom, marquee select, `⇧`-click multi | both canvases |
| 10 | Figma (version history) | time | scrubbing states with live preview | Replay |
| 11 | GitHub (blame, PR files) | diffs | existing muscle memory; we annotate rather than reinvent | diffs, blame, File Detail |
| 12 | Stripe dashboard | density | strict hierarchy at high column counts, tabular numerics | evidence tables, risk tables |
| 13 | Vercel / Geist | restraint | monochrome + one accent, every state designed | tokens, empty/loading states |
| 14 | Raycast | row anatomy | label left, metadata right, action hints on focus | search results, evidence lists |
| 15 | Notion | reading | long-form document comfort | ADR drafts, Reports |
| 16 | Arc / Family | motion | spring physics, shared-element transitions | motion tokens |
| 17 | Apple Photos "Memories" | narrative | scroll-driven spine earned from real data | **Symbol Biography** |
| 18 | Warp / Cursor | dev aesthetic | dark palette readable over long sessions, docked AI panel | theme, right rail |
| — | Cosmograph | time + scale | adaptive timeline binning, cross-filter histograms, in-browser analytical SQL | ideas only — **licence bars the code** |

## Patterns we refuse

- **Chat-first layout** — puts generated text above its evidence, inverting our priority order.
- **3D graphs** — demo-impressive, comprehension-negative, occlusion-heavy.
- **Traffic-light risk colours** — they imply the wrong ordinality and fail for ~8% of men.
- **Glassmorphism over data** — illegible on dense graphs, costs frames.
- **Mystery-meat canvas controls** — inventing pan/zoom bindings when Figma already taught everyone.
- **Spinners** — skeletons that mirror the final layout, or progressive partial data, instead.

## Screenshot library

Keep reference captures in `prior-art/screens/` with filenames
`{reference}-{surface}-{YYYYMM}.png` and a one-line caption in this file's table when a new one
changes a decision. Captures are reference material for our own design work and are not
redistributed.
