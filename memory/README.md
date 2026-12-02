# memory/

Running session and task state. The anti-amnesia layer: anyone (human or agent) should be able to
read `state.md` and know where the project stands in under a minute.

## Files

| File | Tracked | Purpose |
|---|---|---|
| `state.md` | ✅ | **Single source of "where are we."** Current phase, in-flight work, blockers, next actions. Updated at the end of every working session |
| `decisions-pending.md` | ✅ | Decisions made in conversation that are not yet promoted to a design note |
| `sessions/YYYY-MM-DD-slug.md` | ✗ gitignored | Append-only narrative logs of individual sessions |
| `scratch/` | ✗ gitignored | Anything temporary |

## Rules

1. **`state.md` is overwritten, not appended.** It describes the present. History lives in
   `sessions/` and in git.
2. **`sessions/` is append-only** within a session. Never rewrite an earlier entry — note the
   correction instead.
3. **Compact when `sessions/` entries exceed ~500 lines**: distil the durable conclusions into
   `state.md` or a design note, then let the raw log age out.
4. **`decisions-pending.md` must be drained.** An item sitting there for two weeks either becomes a
   design note or gets explicitly dropped with a reason.
5. **No secrets, no customer data, no PII** in any file here, including the gitignored ones.
6. `make context-lint` warns if `state.md` has not been touched in the last 14 days of commits.

## Why `decisions-pending.md` exists

It is the exact leak GitTime is built to detect: a decision made in a conversation, enacted in
code, and never written down. Keeping our own version of that leak visible is both honest and
useful — it is the labelled dataset the undocumented-decision detector gets tested against.
