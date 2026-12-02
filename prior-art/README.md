# prior-art/

Reference material on competitors, adjacent tools, libraries, and research. Load-bearing for this
project: GitTime overlaps a crowded field, so the differentiator has to be stated precisely rather
than assumed.

**House rule: include the rows where they beat us.** A comparison matrix that has us winning every
column is marketing, and it will mislead our own planning.

## Layout

```
tools/      products we compete with or borrow IA from
libraries/  technical dependency evaluations, including licence posture
papers/     research behind the algorithms in math/
ui-references.md  the 18-reference UI/UX survey (summary; full version in design-notes/0002)
```

Each entry: what it does · what it does better than us · what it refuses to do · what we take ·
licence posture · last reviewed date.

## Competitive matrix

| | History analytics | Dependency map | Rationale reconstruction | Undocumented-decision detection | Time-travel replay | Evidence-cited AI |
|---|---|---|---|---|---|---|
| **GitTime** | ✓ | ✓ | **✓ core** | **✓ unique** | ✓ | **✓ core** |
| CodeScene | ✓✓ *(better than us today)* | partial | ✗ | ✗ | partial | ✗ |
| GitKraken | ✓ graph only | ✗ | ✗ | ✗ | ✗ | ✗ |
| CodeArchy | ✗ | ✓✓ *(better map UI)* | ✗ | ✗ | ✗ | partial |
| Sourcegraph / Cody | partial | partial | partial | ✗ | ✗ | partial |
| Sourcetrail | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ |
| Swimm / ADR tools | ✗ | ✗ | manual | ✗ | ✗ | ✗ |
| git-of-theseus, Hercules | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |

**Honest reading of this table.** Two columns are genuinely ours: rationale reconstruction with
citations, and detecting decisions nobody wrote down. Everything else exists somewhere, often
better. CodeScene has years of calibrated analysis we do not; CodeArchy's map is prettier than our
first version will be. The product has to win on the two unique columns, which is exactly why
Symbol Biography is the hero page.

## Licence posture (checked 2026-12-02)

| Library | Licence | Verdict |
|---|---|---|
| Sigma.js, Graphology | MIT | ✅ adopted for the architecture map |
| tree-sitter + grammars | MIT (grammars vary — check each) | ✅ check per grammar at adoption |
| pygit2 / libgit2 | GPL-2.0 **with linking exception** | ✅ usable; the exception is the reason |
| Motion (`motion/react`) | MIT | ✅ |
| shadcn/ui | MIT, source-owned | ✅ |
| DuckDB, pgvector | MIT / PostgreSQL | ✅ |
| **Cosmograph** | **CC BY-NC 4.0 — commercial use prohibited** without a perpetual licence | ❌ **rejected**. Best-in-class, and unusable for a commercial multi-tenant product. Only revisit as a paid licence decision |
| Neo4j Community | GPL-3.0 | ⚠️ deferred anyway; licence makes it worse |

Every new dependency gets a row here before it enters a `package.json` or `pyproject.toml`.
`AGENT.md` §8 prohibits non-commercial licences outright.

## Research to read before writing the matching engines

- SZZ and its refinements — bug-introducing change identification (feeds E6)
- Logical / evolutionary coupling — co-change as coupling independent of imports (feeds E7 scoring)
- Code ownership and software quality — the basis for bus-factor and ownership risk
- Change-impact prediction — the honest accuracy ceiling for the Blast Radius page

Notes go in `papers/`, derivations in `math/`.
