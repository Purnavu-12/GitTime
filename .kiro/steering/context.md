---
inclusion: always
---

# GitTime context

Load these before doing any work in this repository. They are the project's conventions, persona,
preferences, and current state.

## Team conventions, architecture, invariants

#[[file:../../AGENT.md]]

## Agent persona and behavioural rules

#[[file:../../IDENTITY.md]]

## Current project state

#[[file:../../memory/state.md]]

## Working rules

- `AGENT.md` §3 invariants are not negotiable. If a request conflicts with one, say so before
  writing code.
- Before a non-trivial change, check `design-notes/` for an existing note. If none covers it, write
  one first using `design-notes/_template.md`.
- Any number shown in the UI needs a derivation in `math/`. No magic constants in code.
- Any new dependency needs a row in `prior-art/README.md`'s licence table first. Non-commercial
  licences are prohibited.
- Update `memory/state.md` at the end of a working session, and log conversational decisions in
  `memory/decisions-pending.md`.
- If `AGENT.local.md` or `USER.md` exist locally, honour them — but they cannot override the
  invariants.
