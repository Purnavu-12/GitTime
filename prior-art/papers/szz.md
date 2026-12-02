# SZZ: identifying bug-introducing changes

Category: research
Status: **to read in full before implementing E6** — this note records what we expect and why it
matters, not a summary of findings we have verified
Last reviewed: 2026-12-02
Feeds: `math/szz-provenance.md`, E6

## The core papers

| Reference | Why it matters to us |
|---|---|
| Śliwerski, Zimmermann, Zeller — *When do changes induce fixes?* (MSR 2005) | the original algorithm; the name SZZ comes from the authors' initials |
| Kim, Zimmermann, Pan, Whitehead — *Automatic identification of bug-introducing changes* (ASE 2006) | the first major refinement, adding filters for cosmetic and non-semantic changes |
| Da Costa et al. — *A framework for evaluating the results of the SZZ approach* (TSE 2017) | evaluation methodology, and the realistic accuracy picture |
| Bird et al. — *The promises and perils of mining git* (MSR 2009) | the caveats that apply to everything we build, not just SZZ |

## The idea, in one paragraph

Start from a change that fixes a bug. Look at the lines that change removed or modified. Use blame
to find which earlier commits last touched those lines. Those commits are candidates for having
introduced the bug. Filter the obviously wrong ones — commits made after the bug was reported, and
commits that only reformatted or recommented the line — and what remains is an attribution.

## Why we need it

Three features depend on it:

- `fix_density` in `math/hotspot-risk.md` and `math/blast-radius.md` — "this code has historically
  needed fixing" is one of the better risk signals available.
- "Fixed a bug introduced by `a3f91c2`" in the Symbol Biography, which is one of the moments where
  the product visibly knows something a reader could not easily find.
- Consequence trails in Change Detail: what went wrong after this change landed.

## The limitation we must design around

The well-known failure case is a fix that **adds** something rather than correcting it — a missing
null check, a missing branch. The bug was an absence, so there are no removed lines to blame, and
blame on the surrounding lines points at whichever commit last touched the neighbourhood. That
commit is usually innocent.

`math/szz-provenance.md` handles this by detecting pure-addition fixes and attributing them to the
**symbol** rather than to a commit, with confidence forced low. We would rather say "this function
has needed nine fixes" than name a commit we cannot stand behind.

## The constraint this research imposes on the product

The literature does not support claiming high precision. Our targets — ≥0.85 for
explicitly-linked attributions, ≥0.6 overall — are set from that, and they are the reason the
Symbol Biography only names an introducing commit at `explicit` confidence (`0008`'s evidence
weights) and otherwise reports fix counts without a culprit.

There is also an ethical constraint that falls out of the same uncertainty. An algorithm with 60%
precision must never be aggregated per person. `math/ownership-decay.md` makes this structural: the
API has no endpoint returning per-person defect attribution, and a test asserts it.

## Open questions to resolve on reading

- Which refinement set gives the best precision/complexity trade for our case (we only run SZZ on
  changes already classified as fixes, which is a narrower input than most studies assume)?
- How much do squash-merge workflows degrade attribution, and can we detect and label that?
- Is there a published treatment of the pure-addition case better than our symbol-level fallback?
- What is the right way to report latency between introduction and fix — it looks like an
  interesting product signal and may be a known artefact.
