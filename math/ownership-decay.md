# Ownership and knowledge decay

Status: draft — half-life uncalibrated
Last updated: 2026-12-02
Feeds: People page, suggested reviewers, bus-factor warnings, Symbol Biography owner line

## What it measures

Who currently **understands** a piece of code, estimated from who has written and reviewed it and
how recently.

**What it does not measure:** contribution, productivity, or value. This is a load-bearing
constraint on the whole model: a metric that ranks people by lines attributed is a performance
metric by accident, and it will be misused as one. So the People page reports knowledge *coverage
and risk per module*, and never a leaderboard of people. Per-person totals across the repo are not
computed, not stored, and not exposed by the API.

## Derivation

```
knowledge(person, artifact) = Σ_{c ∈ contributions} weight(c) · 2^(−Δt(c)/h)

weight(c):  authored a change touching it        1.0
            reviewed a change touching it        0.4
            authored a change to a tightly
              co-changing artifact (lift ≥ 4)    0.2

h = 365 days  (knowledge half-life)
```

Review carries 0.4 rather than nothing because reviewing code is how a non-author acquires enough
understanding to maintain it — and because reviewers are precisely who the suggested-reviewer
feature should surface.

The co-change term is the speculative one: someone who works constantly on a tightly coupled
neighbour has partial context. Low weight, and the first thing to drop if it does not improve
reviewer prediction.

### Normalised ownership

```
ownership(person, artifact) = knowledge(person, artifact) / Σ_p knowledge(p, artifact)
```

A share, so it is comparable across artifacts of different ages and sizes.

### Bus factor

The smallest number of people whose combined ownership exceeds 50%:

```
bus_factor(artifact) = min{ k : Σ top-k ownership ≥ 0.5 }
```

A bus factor of 1 with the sole owner's last touch 9 months ago is the warning that matters, and it
is two facts shown together rather than one number — `bus_factor = 1` on code someone touched
yesterday is normal and fine.

### Knowledge-loss risk

```
loss_risk(artifact) = (1 − Σ_{p ∈ active} ownership(p, artifact)) · importance(artifact)
```

where `active` means a commit anywhere in the repo within 90 days, and `importance` is the hotspot
percentile from `hotspot-risk.md`. This is the number that answers the actually useful question:
which important code has nobody left who knows it.

## Assumptions

1. Writing code implies understanding it. Weakly true, and false for mechanical changes — which is
   why formatting and dependency-bump changes are excluded from `weight`.
2. Knowledge decays exponentially. A modelling convenience, not a finding. The 365-day half-life is
   a guess and is the main calibration target.
3. Author identity is resolved. E1's identity coalescing across emails, names, and GitHub logins is
   a prerequisite; without it one person looks like four and every bus factor is inflated.

## Failure modes

| Case | Effect | Mitigation |
|---|---|---|
| Unresolved author aliases | bus factor inflated, ownership fragmented | E1 identity coalescing; the People page shows merged identities and allows correction |
| Bots (Dependabot, release bots) | appear as prolific owners | bot accounts excluded entirely from ownership |
| Mass formatting or rename commits | re-attribute whole files to one person | excluded from `weight` |
| Vendored code | attributed to whoever vendored it | path exclusions (`0012`) |
| Pair and mob programming | only the committer gets credit | `Co-authored-by` trailers parsed and credited equally |
| Squash merges | the merger may receive authorship | use the PR author and `Co-authored-by`, never the merge committer |
| Someone who left the company | still holds ownership share until decay erodes it | `active` test in `loss_risk` handles it; UI marks inactive contributors |
| Small repos | bus factor is 1 everywhere, trivially | suppress the warning below a threshold of contributors; it is not news |

## Calibration

The clean validation target is **reviewer prediction**, because ground truth exists: for each held
out PR, does the ranking predict who actually reviewed it?

Dataset: 6 repos, last 90 days held out. Fit `h` and the review/co-change weights to maximise
precision@3 against actual reviewers. Baselines: most recent toucher; most frequent toucher;
`CODEOWNERS` where present (strong, and often the right answer).

Bus factor itself cannot be validated directly — there is no ground truth for "would this team
struggle if X left" short of it happening — so it is presented as a derived indicator with its
inputs visible, never as a prediction.

## Validation

Precision@3 on reviewer prediction must beat "most recent toucher" to justify the model's
complexity. If the co-change term does not contribute, it is removed.

The ethical constraint above is validated by a test, not by intention: the API has no endpoint that
returns per-person totals aggregated across a repository, and a test asserts that no serialiser
exposes one. Making the misuse structurally unavailable is more reliable than documenting that it
would be inappropriate.
