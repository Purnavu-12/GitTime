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
| tree-sitter Python bindings 0.27.0 | MIT | ✅ adopted for E2; [official licence](https://github.com/tree-sitter/tree-sitter/blob/master/LICENSE) |
| tree-sitter-python 0.25.0 | MIT | ✅ adopted for E2; [official licence](https://github.com/tree-sitter/tree-sitter-python/blob/master/LICENSE) |
| tree-sitter-javascript 0.25.0 | MIT | ✅ adopted for E2; [official licence](https://github.com/tree-sitter/tree-sitter-javascript/blob/master/LICENSE) |
| tree-sitter-typescript 0.23.2 | MIT | ✅ adopted for E2; [official licence](https://github.com/tree-sitter/tree-sitter-typescript/blob/master/LICENSE) |
| pygit2 / libgit2 | GPL-2.0 **with linking exception** | ✅ usable; the exception is the reason |
| Motion (`motion/react`) | MIT | ✅ |
| shadcn/ui | MIT, source-owned | ✅ |
| DuckDB, pgvector | MIT / PostgreSQL | ✅ |
| **Cosmograph** | **CC BY-NC 4.0 — commercial use prohibited** without a perpetual licence | ❌ **rejected**. Best-in-class, and unusable for a commercial multi-tenant product. Only revisit as a paid licence decision |
| Neo4j Community | GPL-3.0 | ⚠️ deferred anyway; licence makes it worse |

Every new dependency gets a row here before it enters a `package.json` or `pyproject.toml`.
`AGENT.md` §8 prohibits non-commercial licences outright.

## Entries

**Tools** — [CodeScene](tools/codescene.md) (closest competitor; better analysis today) ·
[GitKraken](tools/gitkraken.md) (Timeline baseline) ·
[CodeArchy](tools/codearchy.md) (Architecture Map baseline) ·
[`_template.md`](tools/_template.md)

**Libraries** — [tree-sitter](libraries/tree-sitter.md) ·
[pygit2 / libgit2](libraries/pygit2.md) ·
[Sigma.js + Graphology](libraries/sigma-js.md)

**Papers** — [SZZ](papers/szz.md) ·
[logical coupling](papers/logical-coupling.md) ·
[code ownership](papers/code-ownership.md)

**UI/UX** — [the 18-reference survey](ui-references.md)

All three paper notes are marked *to read in full* — they record what we need from the literature
and which of our invented constants they should replace, rather than summarising findings we have
verified. Reading them is a prerequisite for calibrating the corresponding `math/` note, not a
nice-to-have: `szz.md` before E6, `logical-coupling.md` before the blast-radius weights,
`code-ownership.md` before the People page ships.

## Still to add

- Sourcegraph / Cody, Sourcetrail, Swimm, git-of-theseus, Hercules — referenced in the matrix
  above and in `ui-references.md`, but without their own entries yet.
- Change-impact prediction literature — the honest accuracy ceiling for the Impact page. Needed
  before we put a number on a risk score.
- A paper note on era / narrative segmentation, when P4 becomes live.

*External source content in this research index is paraphrased for compliance with licensing restrictions.*