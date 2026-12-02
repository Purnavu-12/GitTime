# AGENT.local.md (template)

Copy to `AGENT.local.md`, which is gitignored. Personal overrides and scratch notes.
**Never paste secrets here — reference environment variable names only.**

## Environment

```
# names only, values live in .env.local / your secret manager
GITTIME_DB_URL=
GITTIME_REDIS_URL=
GITHUB_APP_ID=
GITHUB_APP_PRIVATE_KEY_PATH=
LLM_PROVIDER=            # which hosted provider I'm using locally
LLM_MODEL_CHEAP=         # extraction/classification
LLM_MODEL_SYNTHESIS=     # final reasoning
```

## Local preferences

- Test repos I ingest while developing (small histories, fast loops):
- Engines I skip locally to save time (`SKIP_ENGINES=e7,e8`):
- Model I substitute for cost reasons:
- Density mode / theme I develop in:

## Currently debugging

-

## Personal shortcuts

-

## Overrides to AGENT.md

Anything here that contradicts `AGENT.md` applies to *your machine only* and must never be assumed
by a PR. Invariants in `AGENT.md` §3 cannot be overridden locally.
