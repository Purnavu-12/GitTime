# GitKraken

Category: adjacent tool — our visual baseline for the Timeline
URL: https://www.gitkraken.com
Licence: commercial product (not a dependency)
Last reviewed: 2026-12-02 · based on the product screenshot supplied at project kickoff and public
materials

## What it does

A desktop git client with a lane-based commit graph as its centrepiece. Left rail organises local
and remote branches, pull requests, issues, tags, submodules, and CI status; the centre renders the
commit DAG in coloured lanes; the right panel shows the selected commit with author, committer, and
the list of modified files. Integrates with several issue trackers.

## What it does better than us

- **The lane graph itself.** Years of refinement on a genuinely hard layout problem, with
  branch-colour continuity that stays readable at depth.
- **Live git operations** — fetch, push, branch, stash, rebase. We are read-only and always will be.
- **Multi-tracker integration breadth** (GitHub, GitLab, Jira, Trello, and more) versus our
  GitHub-only v1.
- **Desktop performance** on very large repos, with no network round trip.

## What it refuses to do

The graph shows **what** happened, never **why**. A commit row tells you the subject line, the
author, and the files touched. It does not tell you the problem being solved, the alternatives
rejected in review, what the change constrained afterwards, or whether the decision it encodes was
ever written down. There is no analysis layer at all — it is a faithful, beautiful window onto the
DAG.

It is also a client for *doing* git, not a tool for *understanding* a codebase you did not write.

## What we take

- **Lane layout with first-parent continuity**, so the mainline stays on lane 0. The single most
  important readability property — see `design-notes/0009-commit-dag-layout.md`.
- **The left ref rail** as information architecture: refs, PRs, issues, tags as collapsible trees
  with counts.
- Branch-colour continuity keyed to lane index.
- Three-pane arrangement, which our app shell generalises (`0002` §5).

## What we reject

- **Desktop density.** Readable for an expert using it all day, too dense for someone exploring an
  unfamiliar repo for the first time.
- **Showing every commit equally.** Our impact-threshold slider is the direct answer to this: 40k
  commits collapse to the 120 that changed the architecture. It is the main differentiator of our
  Timeline over theirs.
- Write operations, entirely.

## Licence posture

Commercial product, not a dependency. We reimplement lane layout from the published algorithm
family rather than porting anything, and our version is server-side and cached (`0009`), which
theirs — being local — does not need to be.
