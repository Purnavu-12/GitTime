# Logical / evolutionary coupling

Category: research
Status: **to read in full before calibrating E7 scoring** — this note records intent, not verified
findings
Last reviewed: 2026-12-02
Feeds: `math/cochange-coupling.md`, `math/blast-radius.md`, the Architecture Map's ghost edges

## The core papers

| Reference | Why it matters to us |
|---|---|
| Gall, Hajek, Jazayeri — *Detection of logical coupling based on product release history* (ICSM 1998) | the originating idea: coupling inferred from co-evolution rather than from code structure |
| Zimmermann, Weissgerber, Diehl, Zeller — *Mining version histories to guide software changes* (ICSE 2004 / TSE 2005) | association-rule mining over change history; the support/confidence framing we use directly |
| D'Ambros, Lanza, Robbes — work on change coupling and defects | whether coupling predicts problems, which is what `blast-radius.md` assumes |
| Oliva & Gerosa — change coupling studies | the practical caveats about thresholds and noise |

## The idea

If two artifacts repeatedly change in the same commit or the same logical change, they are coupled
in practice, regardless of whether any import, call, or type relationship exists between them. The
association is measured with the standard rule-mining quantities: support (how often together),
confidence (how often `b` given `a`), and lift (how much more often than chance).

## Why it is central to GitTime rather than incidental

Static analysis finds the coupling someone encoded. Co-change finds the coupling nobody encoded —
the implicit contract, the convention two files both honour, the doc that must be updated whenever
a handler changes. That second category is both more surprising to a reader and more often missed
in review, which is exactly why `math/blast-radius.md` weights the historical term (0.40) above the
static term (0.35).

That weighting is a **hypothesis**, and the calibration in `blast-radius.md` is designed to falsify
it: if static reachability alone beats the fused model on precision@10, the historical term gets
deleted rather than shipped.

## What the literature should settle for us

Open questions we take into the reading:

- **Unit of change.** Most studies use the commit. We use a `Change` (a PR, or a commit cluster) to
  remove the squash-vs-merge confound — a decision recorded in `math/cochange-coupling.md` and not
  yet supported by a citation. Does anyone treat this properly?
- **Recency decay.** Our 180-day half-life is invented. Is there published guidance?
- **Significance gating.** We use support ≥ 3, lift ≥ 1.5, and Fisher's exact p < 0.05. The
  thresholds in the literature vary widely and most papers do not test significance at all.
- **Bulk-commit contamination.** A 400-file formatting commit couples everything to everything. Our
  P95 file-count cut is a blunt instrument; better approaches likely exist.
- **Does coupling actually predict defects**, or only future co-change? These are different claims
  and we only need the second one, which is the easier and more defensible position.

## The claim we are careful not to make

Co-change is correlation. It does not establish that two artifacts *must* change together, or that
the coupling is undesirable. A pair that always changes together may be a well-factored pair of
collaborators or a latent design problem, and the data cannot tell them apart. `0002`'s ghost-edge
treatment on the Architecture Map — dashed, non-structural, labelled — exists to keep that
distinction visible, and the Blast Radius page's per-row reasons say "changed together in 23 of
your last 31 PRs" rather than "depends on".
