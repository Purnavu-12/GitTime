# CodeArchy

Category: adjacent tool — our visual baseline for the Architecture Map
URL: see vendor materials
Licence: commercial product (not a dependency)
Last reviewed: 2026-12-02 · based on the product screenshot supplied at project kickoff

## What it does

Renders a codebase as an explorable architecture map. Modules are grouped into labelled, colour-
coded clusters (Services/Logic, Types/Interfaces, Views/UI, Models/Data, Utilities, and so on) with
per-category counts in a left-rail legend. View modes switch between System, Flow, and Dense
layouts. An AI panel produces narrations and explanations about the loaded graph, and the map
exports to SVG and PNG. A status line reports files analysed, symbols found, dependencies, and
languages detected.

## What it does better than us

- **The map's visual quality.** Cluster bounding boxes, label placement, and category colour are
  cleanly executed. Our first version will not look this good.
- **Legend-as-legend-and-filter** with live counts, which is a small thing done well.
- **Immediate comprehension.** You understand the shape of a codebase in seconds.
- **Export** as a first-class action — people put these diagrams in documents.

## What it refuses to do

**It has no time axis.** The map is a snapshot of the current state, which means it cannot answer
what the architecture looked like before a decision, what changed after it, or how a module came to
depend on another. It also has no history analysis: no churn, no co-change, no ownership, no issue
or PR context.

It shows structure. It does not show evolution, and evolution is where rationale lives.

## What we take

- **Cluster bounding boxes with labels and counts** as the default `System` mode treatment.
- **Legend doubling as a filter**, which is strictly better than a separate filter panel.
- The **mode segmented control** (System / Flow / Dense), to which we add `Diff`.
- A **docked AI narration panel** rather than a floating chat — `0002` §5 generalises this into the
  right-hand evidence rail.
- Status line reporting what was analysed, which sets honest expectations. Ours extends it with the
  language tier from `0012`.

## What we reject

- **The single-snapshot model.** Adding the time axis — scrubber, replay, and `Diff` mode — is the
  whole point of our version (`0002` §6.3).
- **Uncited AI narration.** A narration panel that explains a graph without citing commits, PRs, or
  issues is exactly what `AGENT.md` invariant #1 forbids. Our map's explanations carry evidence
  chips or they do not render.

## Licence posture

Commercial product, not a dependency. We take interaction patterns and visual grammar, not code.
Our implementation is Sigma.js + Graphology (MIT) per `0002` §3.1.
