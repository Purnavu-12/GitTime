# Sigma.js + Graphology

Category: library — adopted for the Architecture Map
URL: https://www.sigmajs.org · https://graphology.github.io
Licence: MIT
Last reviewed: 2026-12-02
Decision: **adopted** (`design-notes/0002` §3.1)

## What it does

[A WebGL-powered JavaScript library for interactive graph visualisation, built on
graphology](https://www.sigmajs.org/). Graphology is the data structure and algorithm layer
(traversal, layouts, metrics); Sigma is the renderer and interaction layer.

## Why we chose it

- **WebGL rendering.** Published comparisons put interactive ceilings at roughly 2,000 nodes for
  SVG, 3,000–5,000 for Canvas, and around 7,000 for WebGL
  ([Strapi, 2026](https://strapi.io/blog/chart-libraries)) — and our `System` mode targets a 5k
  node / 15k edge interaction budget.
- **It is the standard recommendation at our scale.** A 2026 React graph library survey recommends
  [reagraph below ~10,000 nodes and Sigma.js with Graphology when you need to go
  further](https://redsurgetechnology.com/blog/react-graph-library-guide). We sit at the boundary,
  and we would rather start on the library that does not need replacing.
- **MIT**, which after the Cosmograph problem is not a minor consideration.
- **Separation of data from rendering.** Graphology graphs are usable in a Web Worker for layout,
  which `0002` §8 requires (zero React re-renders during pan).

## What it does worse than the alternatives

- **No React-native API.** reagraph is far more pleasant to use for a React team, with built-in
  layouts and declarative props. We take the ergonomic hit for headroom.
- **Not as fast as Cosmograph**, which does GPU force simulation and claims multi-million-node
  graphs — and is barred by licence.
- **Imperative integration.** Sigma owns its canvas, so React wraps it rather than describing it.
  Expect a bespoke wrapper component and a lifecycle to get right.
- **Styling is programmatic**, not CSS, so our design tokens must be read from CSS custom
  properties and passed into the renderer rather than applied by class.

## What we must build ourselves

- Cluster bounding boxes with labels (the CodeArchy treatment) — not built in.
- Edge bundling above ~800 edges.
- Focus+context dimming (`F` key).
- Level-of-detail collapse to module nodes above the interaction ceiling.
- The accessible table twin required by `AGENT.md` invariant #10, because
  [Canvas and WebGL output is invisible to screen readers without developer-added text](https://strapi.io/blog/chart-libraries).

## Rejected alternatives

| Library | Why not |
|---|---|
| React Flow | renders each node as a React component and each edge as SVG; excellent for editors, wrong for 5k-node analysis views |
| reagraph | better API, ceiling around 10k nodes; a plausible choice we may regret not taking if our graphs stay small |
| Cytoscape.js | strong analysis algorithms, Canvas rendering ceiling |
| Cosmograph | best performance and a built-in adaptive timeline; **CC BY-NC 4.0 bars commercial use** |
| react-force-graph-3d | 3D, which `0002` §11 rejects on comprehension grounds |

## Pin and review

Pin the minor version. Re-evaluate if our node counts stay reliably below 5k (reagraph becomes
attractive) or exceed 50k (consider a licensed Cosmograph).

*Content from the cited sources was rephrased for compliance with licensing restrictions.*
