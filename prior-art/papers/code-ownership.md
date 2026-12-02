# Code ownership, experience, and quality

Category: research
Status: **to read in full before shipping the People page** — intent, not verified findings
Last reviewed: 2026-12-02
Feeds: `math/ownership-decay.md`, People page, suggested reviewers

## The core papers

| Reference | Why it matters to us |
|---|---|
| Bird, Nagappan, Murphy, Gall, Devanbu — *Don't touch my code! Examining the effects of ownership on software quality* (FSE 2011) | the canonical treatment of ownership concentration and defects |
| Rahman & Devanbu — *Ownership, experience and defects* (ICSE 2011) | separates ownership from experience, which our model conflates |
| Mockus — work on knowledge loss and developer turnover | the basis for treating knowledge as decaying |
| Avelino et al. — work on bus factor / truck factor estimation | how others define the number we display |

## What we need from this literature

Three specific things, in order of how much the product depends on them:

1. **A defensible bus-factor definition.** Ours is "the smallest set of people whose combined
   ownership exceeds 50%", which is a reasonable-sounding choice we invented. Published definitions
   exist and we should use one rather than a homemade variant, because this number goes on a
   dashboard where someone may act on it.
2. **Whether knowledge decay is exponential.** `math/ownership-decay.md` uses a 365-day half-life
   because exponential decay is mathematically convenient, and says so. If the literature supports
   a different shape, we should use it.
3. **Whether review counts as knowledge acquisition, and how much.** Our model weights a review at
   0.4 of an authorship, which is a guess that happens to matter a lot for the suggested-reviewer
   feature.

## The ethical constraint, which comes first

This is the one area of the product where the research could lead us somewhere we should not go.
Ownership data trivially becomes a performance metric: lines attributed per person, defects
attributed per person, "top contributors". Those numbers will be misused the moment they exist,
and the misuse harms people.

So `math/ownership-decay.md` makes the restriction structural rather than advisory:

- Ownership is reported **per module**, as coverage and risk. Never per person across a repository.
- No endpoint returns per-person aggregates, and a test asserts no serialiser exposes one.
- Defect attribution from `szz-provenance.md` is never joined to a person.

We report "this module has one owner and they last touched it nine months ago" — a fact about
organisational risk. We do not report "Mira owns 34% of the codebase" — a fact about Mira that
somebody will put in a review.

## The validation strategy the literature cannot give us

Bus factor has no ground truth short of someone actually leaving, so it cannot be validated
directly. The tractable proxy is **reviewer prediction**: for a held-out PR, does the ownership
ranking predict who actually reviewed it? Baselines to beat are "most recent toucher", "most
frequent toucher", and `CODEOWNERS` where it exists — the last of which is strong, often correct,
and a reminder that the simple answer is sometimes the right one.

## Open questions to resolve on reading

- Which ownership metric — share of commits, share of lines, share of touched files — correlates
  best with who can actually maintain the code?
- How is turnover handled in the published bus-factor definitions? Our `active within 90 days` test
  is arbitrary.
- Does the literature distinguish "wrote it" from "understands it" in any measurable way, or is
  that distinction only available through interviews?
