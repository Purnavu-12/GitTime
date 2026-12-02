# pygit2 / libgit2

Category: library — adopted for E1 (git archaeologist)
URL: https://www.pygit2.org · https://libgit2.org
Licence: libgit2 and pygit2 are GPL-2.0 **with a linking exception**
Last reviewed: 2026-12-02
Decision: **adopted** (`design-notes/0001` §3, `AGENT.md` §8)

## What it does

Python bindings to libgit2, a standalone reimplementation of git's core as a linkable library.
In-process access to the object database, commit graph, trees, blobs, diffs, blame, and reference
resolution — without spawning the `git` binary.

## Why in-process matters more than it sounds

`AGENT.md` §8 prohibits shelling out to `git` per commit, and this is why: walking 50,000 commits
with a subprocess per commit costs 50,000 process spawns plus 50,000 repository open-and-index
operations. In-process, the repository and its object database are opened once and the walk is a
loop over memory-mapped objects. The difference is not a constant factor; it is the difference
between a twenty-minute ingest and an overnight one.

Specific capabilities we depend on:

- **Revwalk** with topological and time ordering, which drives both E1 and `0009`'s lane layout.
- **Diff with rename and copy detection**, including the similarity index that produces `0001`'s
  `FileVersion.similarity` and the `path_chain` that `0004`'s cascade steps 2 and 3 rely on.
- **Blame**, which is the whole basis of `math/szz-provenance.md`.
- **Direct blob access by OID**, which is what makes caching parsed ASTs by `blob_sha` possible.
- **Merge-base**, for ancestry questions.

## What it does worse than the alternatives

- **Not a complete git.** Some porcelain behaviour differs from the `git` CLI in edge cases, and a
  few operations are missing or awkward. Expect occasional fallbacks to the CLI for one-off
  operations outside the hot loop.
- **Blame is expensive** regardless of implementation. SZZ over a large repo is the second most
  expensive engine after parsing, and `math/szz-provenance.md` only runs it on fix changes rather
  than everywhere.
- **Rename detection is heuristic**, with a similarity threshold. A missed rename propagates into
  `0004` as a false split, which is the acceptable direction of error but still an error.
- **GIL considerations.** Heavy C-side work releases it inconsistently; E1 is one worker per repo
  and parallel across repos (`0004` §Scale notes the same constraint for E2).

## Licence posture

GPL-2.0 **with a linking exception**, which is the reason this is usable in a closed-source
commercial product — the exception explicitly permits linking from differently licensed code.
Without it, libgit2 would be unusable for us and the alternative would be shelling out to the `git`
binary, which `AGENT.md` prohibits on performance grounds. Worth recording clearly, because a
reviewer seeing "GPL" in a dependency list will reasonably ask.

## Rejected alternatives

| Approach | Why not |
|---|---|
| `git` CLI via subprocess | process spawn and repo open per invocation; prohibited in the hot loop |
| GitPython | convenient wrapper that still shells out for most operations |
| dulwich (pure Python) | no C dependency and considerably slower on large histories |
| go-git via a service | fast, and introduces a second language and an RPC boundary into the ingestion path |
| GitHub API for history | rate-limited, paginated, no blame at line granularity, and unusable at 50k commits |
