# CodeScene

Category: competitor — the closest one
URL: https://codescene.com
Licence: commercial product (not a dependency)
Last reviewed: 2026-12-02 · based on public materials; **needs a hands-on trial before we make
claims in marketing**

## What it does

Behavioural code analysis: mines version-control history to find hotspots (change frequency ×
complexity), change coupling between files, code health metrics, and knowledge distribution
including bus-factor risk. Aimed at engineering managers and architects as much as at developers.

## What it does better than us

Required section, and the list is long.

- **Mature, validated analysis.** Years of calibration and published research behind the hotspot
  and coupling models. Our `math/hotspot-risk.md` explicitly sets "beat churn alone" as the bar,
  which is a much lower bar than theirs.
- **Code health scoring** across many languages, with trend tracking over time.
- **Organisational analysis** — coordination costs across teams, which we have deliberately scoped
  out.
- **Credibility with management.** They have the case studies. We have a design note.

Our hotspots will not be better than theirs at launch, and `prior-art/README.md` says so.

## What it refuses to do

- **It does not reconstruct rationale.** It tells you a file is a hotspot; it does not tell you why
  the file exists, what decision created it, or what problem the last ten commits were solving.
- No issue/PR thread synthesis — the discussion where the reasoning lives is not an input.
- No detection of decisions that were made and never documented.
- No symbol-level biography. Analysis is file- and module-level.
- No conversational interface over history with citations.

That gap is the entire product thesis. They answer "where is the risk"; we answer "why is it like
this".

## What we take

- Hotspot visual grammar — circle packing, risk colour, the manager-readable framing.
- The honest ordinal risk ramp instead of traffic lights.
- The framing discipline: hotspots are "where attention goes", not "what is bad". Their materials
  are careful about this and ours must be too (`math/hotspot-risk.md`).
- Change coupling as a first-class concept rather than a curiosity, which validated our decision to
  weight the historical term above the static one in `math/blast-radius.md`.

## What we reject

- The management-reporting emphasis. Our user is the engineer who has to modify the code this
  afternoon, and a dashboard aimed at their director is a different product.
- File-level granularity as the ceiling. Symbol-level is where the interesting questions live.

## Licence posture

Commercial SaaS, not a dependency. No licence interaction. Their published research is citable and
goes in `papers/`.

## Competitive summary

The tool we will be compared against on analysis quality, and the comparison will not flatter us
for a while. We win by being a different kind of tool that happens to compute some of the same
numbers — and we lose immediately if we position ourselves as a cheaper CodeScene.
