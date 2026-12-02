import Link from "next/link";
import { EvidenceChip } from "@/components/evidence-chip";
import { Notice } from "@/components/notice";
import { StatusPill } from "@/components/status-pill";
import { formatCommitDate, shortSha } from "@/lib/format";
import type { CommitDetail, CommitLookup, FileChange } from "@/lib/types";

const statusLabel: Record<string, string> = {
  A: "added",
  D: "deleted",
  M: "modified",
  R: "renamed",
  C: "copied",
  T: "type changed",
  U: "unmerged",
};

function collapseWhitespace(value: string): string {
  return value.normalize("NFKC").split(/\s+/).filter(Boolean).join(" ");
}

function displayPath(change: FileChange): string {
  if (change.status === "R" && change.oldPath && change.newPath) {
    return `${change.oldPath} → ${change.newPath}`;
  }
  return change.newPath ?? change.oldPath ?? "(unknown path)";
}

function Quotation({ detail }: { detail: CommitDetail }) {
  const evidence = detail.evidence[0];
  const stored = collapseWhitespace([detail.subject, detail.body].filter(Boolean).join("\n"));
  if (!evidence || detail.source === "preview") {
    return (
      <div>
        <p className="text-[12px] text-text-tertiary">Preview record</p>
        <p className="mt-1 text-[13px] leading-[20px] text-text-secondary">{detail.subject}</p>
        <p className="mt-2 text-[12px] leading-[18px] text-text-tertiary">
          Synthetic preview rows do not receive evidence identifiers.
        </p>
      </div>
    );
  }

  const citedEntireMessage = evidence.excerpt === stored;
  return (
    <div className="space-y-3">
      <EvidenceChip evidence={evidence} />
      <blockquote className="border-l border-accent pl-3">
        <p className="text-[12px] text-text-tertiary">The commit message states</p>
        <p className="mt-1 text-[13px] leading-[20px] text-text-primary">{evidence.excerpt}</p>
      </blockquote>
      {!citedEntireMessage && (
        <details className="rounded-card border border-border-subtle bg-surface-1 p-3">
          <summary className="cursor-pointer text-[12px] text-text-secondary">Rest of the stored message</summary>
          <p className="mt-2 whitespace-pre-wrap break-words text-[12px] leading-[18px] text-text-secondary">
            {[detail.subject, detail.body].filter(Boolean).join("\n\n")}
          </p>
          {detail.bodyTruncated && (
            <p className="mt-2 text-[12px] text-text-tertiary">The stored message is longer than this response includes.</p>
          )}
        </details>
      )}
    </div>
  );
}

function FileChanges({ detail }: { detail: CommitDetail }) {
  if (detail.source === "preview") {
    return <p className="text-[12px] leading-[18px] text-text-tertiary">Preview commits have no diff facts.</p>;
  }
  if (detail.fileChangeTotal === 0) {
    return <p className="text-[13px] text-text-secondary">The diff shows no file changes.</p>;
  }
  const hidden = detail.fileChangeTotal - detail.fileChanges.length;
  return (
    <div>
      <p className="text-[12px] text-text-tertiary">The diff shows</p>
      <div className="mt-2 max-h-80 overflow-auto rounded-card border border-border-subtle">
        <table className="w-full border-collapse text-left">
          <caption className="sr-only">Files changed in {shortSha(detail.sha)}</caption>
          <thead className="sticky top-0 bg-surface-2 text-[11px] uppercase tracking-wider text-text-tertiary">
            <tr>
              <th scope="col" className="px-2 py-2 font-medium">File</th>
              <th scope="col" className="px-2 py-2 font-medium">Change</th>
              <th scope="col" className="px-2 py-2 text-right font-medium">Lines</th>
            </tr>
          </thead>
          <tbody>
            {detail.fileChanges.map((change) => (
              <tr key={`${change.status}:${change.oldPath ?? ""}:${change.newPath ?? ""}:${change.url}`} className="border-t border-border-subtle">
                <td className="px-2 py-2 align-top">
                  <a href={change.url} target="_blank" rel="noreferrer" className="break-all text-[12px] text-text-secondary underline decoration-border-strong underline-offset-2 hover:text-text-primary">
                    {displayPath(change)}
                  </a>
                </td>
                <td className="px-2 py-2 align-top text-[12px] text-text-tertiary">{statusLabel[change.status] ?? change.status}</td>
                <td className="numeric whitespace-nowrap px-2 py-2 text-right align-top text-[12px] text-text-secondary">
                  +{change.additions} −{change.deletions}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {hidden > 0 && (
        <p className="mt-2 text-[12px] text-text-tertiary">Showing {detail.fileChanges.length} of {detail.fileChangeTotal} files. The rest stay in the durable record.</p>
      )}
    </div>
  );
}

export function EvidenceRail({
  lookup = null,
  onPage = true,
  parentHref,
}: {
  lookup?: CommitLookup | null;
  onPage?: boolean;
  parentHref?: (sha: string) => string;
}) {
  const detail = lookup?.status === "found" ? lookup.detail : null;
  return (
    <div className="xl:sticky xl:top-28 xl:max-h-[calc(100vh-8rem)] xl:overflow-y-auto">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-[11px] font-medium uppercase tracking-wider text-text-tertiary">Repository facts</h2>
        <StatusPill>Git only</StatusPill>
      </div>

      {!lookup && (
        <p className="mt-4 max-w-sm text-[13px] leading-[20px] text-text-tertiary">
          Select a commit to read its message as a quotation and list the files the diff touched. Press J or K to move through the table.
        </p>
      )}
      {lookup?.status === "missing" && <p className="mt-4 text-[13px] leading-[20px] text-text-secondary">No durable commit matches that identifier.</p>}
      {lookup?.status === "ambiguous" && <p className="mt-4 text-[13px] leading-[20px] text-text-secondary">That prefix matches more than one commit. Open one from the table instead of guessing.</p>}
      {lookup?.status === "invalid" && <p className="mt-4 text-[13px] leading-[20px] text-text-secondary">A commit identifier has to be hexadecimal.</p>}
      {lookup?.status === "unavailable" && <Notice title="Commit details unavailable">The timeline remains usable, but the selected commit detail request failed. Try selecting it again.</Notice>}

      {detail && (
        <div className="mt-5 space-y-5">
          {detail.source === "preview" && <StatusPill tone="accent">Preview data</StatusPill>}
          {!detail.reachable && <Notice title="Unreachable commit">This commit is retained, but it is no longer reachable from the ingested head.</Notice>}
          {!onPage && <p className="text-[12px] leading-[18px] text-text-tertiary">This commit is outside the current page. Its record is still the one selected in the URL.</p>}

          <div>
            <p className="text-[12px] text-text-tertiary">Selected commit</p>
            <code className="mt-1 block break-all text-[13px] text-accent">{detail.sha}</code>
          </div>

          <div className="flex flex-wrap gap-2">
            {detail.isMerge && <StatusPill>merge</StatusPill>}
            {detail.isRevert && <StatusPill tone="warning">revert prefix</StatusPill>}
          </div>

          <Quotation detail={detail} />

          <div>
            <p className="text-[12px] text-text-tertiary">Times</p>
            <p className="mt-1 text-[13px] text-text-secondary">Committed {formatCommitDate(detail.committedAt)}</p>
            {detail.committedAt !== detail.authoredAt && (
              <p className="mt-1 text-[12px] text-text-tertiary">Authored {formatCommitDate(detail.authoredAt)}</p>
            )}
            <p className="mt-1 text-[13px] text-text-secondary">{detail.authorName}</p>
          </div>

          <div>
            <p className="text-[12px] text-text-tertiary">Ancestry</p>
            {detail.parents.length === 0 ? (
              <p className="mt-1 text-[13px] text-text-secondary">Root commit</p>
            ) : (
              <ul className="mt-1 space-y-1">
                {detail.parents.map((parent) => (
                  <li key={parent}>
                    {parentHref ? (
                      <Link href={parentHref(parent)} className="font-mono text-[12px] text-text-secondary underline decoration-border-strong underline-offset-4 hover:text-text-primary">{shortSha(parent)}</Link>
                    ) : (
                      <code className="font-mono text-[12px] text-text-secondary">{shortSha(parent)}</code>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <FileChanges detail={detail} />

          <div className="rounded-card border border-border-subtle bg-surface-1 p-4">
            <p className="text-[13px] font-medium">No generated rationale</p>
            <p className="mt-1 text-[12px] leading-[18px] text-text-tertiary">
              {detail.isRevert
                ? "The subject uses a revert prefix. That is not proof of which change it undoes."
                : "This pane quotes the commit and lists the diff. It does not infer why the change was made."}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
