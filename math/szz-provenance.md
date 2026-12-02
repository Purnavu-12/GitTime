# SZZ bug provenance

Status: draft
Last updated: 2026-12-02
Feeds: `fix_density` in `hotspot-risk.md` and `blast-radius.md`, "fixed a bug introduced by …" in
Symbol Biography, consequence trails in Change Detail
Reference: `prior-art/papers/szz.md`

## What it measures

For a bug-fixing change, which earlier change **introduced** the lines it corrected.

**What it does not measure:** blame in any moral sense, or developer quality. The UI must never
aggregate this per person — "commits that later needed fixing" is a property of code under
evolution, not of the author, and presenting it as the latter would be both unkind and wrong. This
is an explicit product constraint, not a nicety.

## Derivation

1. **Identify fix changes.** Classification from E3/`Change.classification = fix`, strengthened by
   an explicit issue link where the issue is labelled bug. Keyword-only detection ("fix typo") is
   too noisy to stand alone.
2. **Take the lines the fix removed or modified** in each touched file.
3. **Blame those lines** at the fix's parent commit → candidate introducing commits.
4. **Filter candidates:**
   - drop commits after the bug was first reported (they cannot have caused it)
   - drop whitespace-only, formatting-only, and comment-only commits — they touched the line
     without changing behaviour, which is classic SZZ noise
   - drop mass-move commits (a file rename re-attributes every line to the renamer)
   - drop commits outside the repo's first-parent mainline if the fix is on mainline
5. **Score remaining candidates** by share of the fix's modified lines attributed to each, and keep
   those above 20%. A fix may legitimately have several introducing commits.

```
confidence = explicit  if the fix links a bug issue AND exactly one candidate survives
             medium    if 1 candidate, no issue link
             low       if ≥2 candidates, or any filter was ambiguous
```

Confidence maps onto `0008`'s evidence weights: an `explicit` link is `direct`, the rest are
`circumstantial`. A low-confidence attribution renders dotted with a `~` prefix per `0002` §4.2,
because "this commit caused that bug" is a serious claim to make about someone's work.

## Assumptions

1. The fix's modified lines are the buggy lines. False for fixes that *add* a missing check — the
   bug was an absence, and blame points at whatever line happened to sit nearby. This is SZZ's
   best-known weakness and we cannot solve it.
2. Fix classification is accurate.
3. Line-level blame survives the history. Rebases and squashes degrade it.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Fix adds a missing guard rather than correcting a line | attributes the bug to an adjacent innocent commit | detect "pure addition" fixes (no lines removed) and attribute to the **symbol**, not a commit; confidence forced to low |
| Reformat between introduction and fix | blame points at the formatter | formatting-only commits filtered in step 4 |
| File renamed in between | blame points at the renamer | mass-move filter, plus E1's rename chain to walk through |
| Squashed history | one commit holds weeks of work | attribution is technically correct and practically useless; label it as a squashed attribution |
| Long-latency bugs (years) | attribution is correct and unhelpful | still shown, with the latency stated — "introduced 3 years earlier" is itself interesting |
| Fix that is itself buggy, fixed again | chains of attribution | render as a chain in the biography; it is a real and informative pattern |
| Revert commits | appear as fixes attributing to the reverted commit | reverts are classified separately and excluded from SZZ |

## Calibration

Dataset: repos that reference issue numbers in both fixes and the introducing discussion, where a
subset of attributions can be human-verified. 80 manually checked attributions across 4 repos.

Targets:
- precision of `explicit`-confidence attributions ≥ 0.85
- precision of all attributions ≥ 0.6 (SZZ's realistic ceiling; the literature does not support
  claiming better)
- zero attributions surfaced at `high` confidence when ≥2 candidates survive

The 20% line-share threshold and the filter set are the tunable parts.

## Validation

`fix_density` is a *derived consumer* of this, and it only needs attribution to be right in
aggregate. The Symbol Biography's "fixed a bug introduced by a3f91c2" needs it right individually,
which is a much higher bar — so that claim renders only at `explicit` confidence. Everywhere else
we say "this symbol has needed 9 fixes" and avoid naming a culprit, which is the honest version of
the same information.
