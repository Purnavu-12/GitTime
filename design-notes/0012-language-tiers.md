# 0012 — Language tiers

Status: accepted
Date: 2026-12-02
Related: 0001 §3 (E2, E5), 0004 (symbol identity)
Revisit when: a tier-1 language's symbol precision drops below the 0004 gate, or demand
concentrates on a tier-3 language
Blocks: E2, E5, the repo dashboard's capability badge

---

## Problem

GitTime claims to explain any GitHub repository. Symbol-level analysis requires a parser, a symbol
extraction query, and a dependency extraction query **per language**, each of which needs fixtures
and calibration under `0004`. Supporting 30 languages badly would make every biography unreliable
and every dependency graph incomplete, which is worse than supporting three honestly.

So support is tiered, and the tier is **stated in the UI per repository**. A user looking at a Rust
repo must know they are seeing git-level analysis, not symbol-level, before they conclude our
symbol tracking is broken.

## The tiers

| Tier | Capability | Requires |
|---|---|---|
| **1 — full** | symbols, symbol identity across time, biographies, dependency edges, blast radius, architecture map | tree-sitter grammar + symbol query + import/call query + `0004` fixture suite passing |
| **2 — symbols only** | symbols and biographies; no dependency edges, so no blast radius or map nodes for these files | grammar + symbol query + fixtures |
| **3 — git only** | commits, churn, co-change, ownership, hotspots, blame, issue/PR linkage, eras, decisions | nothing beyond E1 |

**Tier 3 is not a failure state, and the product must not present it as one.** Co-change coupling,
hotspots, ownership, bus factor, the Decision Ledger, and the undocumented-decision detector are
all language-agnostic. A Haskell repo still gets the differentiating feature. Only the
symbol-level pages degrade.

## P0 assignment

**Tier 1: TypeScript / JavaScript, Python.**

Chosen for coverage of the target audience rather than for ease. Between them they cover the
majority of what the kind of engineer who wants this tool works on daily, and both have mature,
well-tested tree-sitter grammars.

**Tier 2 candidates, in the order we would add them:** Go, Java, Rust, C#, Ruby. Go first — simple
grammar, explicit imports, and it promotes to tier 1 cheaply.

**Tier 3: everything else**, which is most of GitHub and is fine.

## Per-language work required for tier 1

```
engines/e2_symbols/languages/{lang}/
  grammar.py           tree-sitter grammar binding and version pin
  symbols.scm          query: functions, classes, methods, types, modules
  deps.scm             query: imports, calls, type references, inheritance
  normalise.py         qualified-name construction, signature normalisation
  thresholds.py        0004 cascade thresholds for this language
tests/fixtures/lang/{lang}/
  refactorings/        the 30-case 0004 suite, written in this language
  parse/               golden symbol-set snapshots
```

Promotion gate: the `0004` fixture suite passes with **zero false merges** in that language.
Nothing is promoted on the basis that it parses.

### Why thresholds are per-language

`0004`'s cascade compares normalised signatures and body shingles, and the two tier-1 languages
behave differently enough to need separate calibration:

- **TypeScript** has overload sets, so one logical function can have several declarations. It has
  structural typing, so a signature hash over type *names* is misleading — normalise to a
  structural shape. Arrow functions assigned to consts need treating as named symbols, and
  `.d.ts` declarations are not implementations and must not produce biographies.
- **Python** has decorators that replace the function they wrap, `@overload` stubs, dynamic
  definitions invisible to a static parse, and optional type annotations — so `signature_hash` is
  frequently arity-only, which weakens cascade step 4 and makes step 5's body comparison carry more
  load.

`math/symbol-identity.md` records the per-language values and the fixture results behind them.

## Exclusions, which matter more than the tier list

Vendored and generated code wrecks every metric we compute: it inflates churn, invents co-change
coupling across unrelated modules, and dominates hotspot rankings. Default exclusions, overridable
per repo in settings:

```
vendor/  node_modules/  third_party/  dist/  build/  out/  target/
.min.js  *.bundle.*  *.generated.*  *_pb2.py  *.pb.go  *.d.ts (tier-1 symbol extraction only)
package-lock.json  yarn.lock  pnpm-lock.yaml  poetry.lock  Cargo.lock  go.sum
migrations/ (churn only — excluded from co-change, included in history)
```

Detection assists the default: a file whose first lines match a generated-code banner, or whose
diff history shows only whole-file replacements, is flagged as probably generated and surfaced for
one-click exclusion. Silent exclusion of something the user cares about is as bad as including
noise, so exclusions are always visible and reversible on the settings page.

## Surfacing the tier

- **Repo dashboard** carries a capability badge: `Full analysis · TypeScript 78%, Python 14%` or
  `Git-level analysis · Rust (symbol analysis not yet supported)`.
- **Mixed repos are the normal case.** Tier is per file, computed from the language breakdown, and
  the badge reports the weighted share. A repo that is 70% tier-1 gets biographies for 70% of its
  code and must say which 70%.
- **Symbol pages do not exist for tier-3 files** rather than existing and being empty. The File
  Detail page for such a file shows git-level history and an explicit note about why there is no
  symbol view.
- **Blast radius falls back** to the historical co-change term alone when the seed is in a tier-2
  or tier-3 file, and labels itself as such. `math/blast-radius.md` requires this: a risk score
  computed from half its inputs must say so, or it is a fake number.

## Rejected alternatives

- **Universal shallow support via regex symbol extraction.** Covers every language and produces
  wrong symbols, which poisons the biographies — the one place we cannot afford to be approximately
  right.
- **LSP-per-language instead of tree-sitter.** Far more accurate and requires a working build of
  the repo at every commit in history, which is impossible for arbitrary repos at arbitrary points
  in time. Tree-sitter parses broken and incomplete code, which is exactly the situation historical
  analysis lives in.
- **Ship tier-1 for six languages at launch.** Six fixture suites, six calibrations, and six ways
  for `0004`'s gate to fail quietly. Two done properly beats six done hopefully.
- **Hide the tier from users.** Then our honest limitation reads as a bug in our core feature.
