"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect } from "react";
import { StatusPill } from "@/components/status-pill";
import { formatCommitDate, shortSha } from "@/lib/format";
import type { Commit } from "@/lib/types";

export function TimelineTable({ commits, selected }: { commits: Commit[]; selected: string }) {
  const router = useRouter();
  const searchParams = useSearchParams();

  const selectCommit = useCallback((sha: string) => {
    const next = new URLSearchParams(searchParams.toString());
    next.set("selected", sha);
    router.replace(`?${next.toString()}`, { scroll: false });
  }, [router, searchParams]);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      const target = event.target;
      if (
        target instanceof Element
        && target.closest("dialog, [role='dialog'], a, button, input, select, textarea, [contenteditable='true']")
      ) return;
      if (event.key.toLowerCase() !== "j" && event.key.toLowerCase() !== "k") return;
      if (commits.length === 0) return;

      event.preventDefault();
      const current = commits.findIndex((commit) => commit.sha === selected);
      const direction = event.key.toLowerCase() === "j" ? 1 : -1;
      const nextIndex = current < 0 ? 0 : Math.min(Math.max(current + direction, 0), commits.length - 1);
      const nextCommit = commits[nextIndex];
      if (nextCommit) selectCommit(nextCommit.sha);
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [commits, selectCommit, selected]);

  async function copyAndSelect(commit: Commit) {
    selectCommit(commit.sha);
    await navigator.clipboard?.writeText(commit.sha);
  }

  return (
    <div className="overflow-x-auto rounded-panel border border-border-subtle bg-surface-1">
      <table className="w-full min-w-[48rem] border-collapse text-left">
        <caption className="sr-only">Commits ordered from newest to oldest. Use J and K to change selection.</caption>
        <thead>
          <tr className="border-b border-border-strong text-[11px] uppercase tracking-wider text-text-tertiary">
            <th scope="col" className="w-28 px-4 py-3 font-medium">Commit</th>
            <th scope="col" className="w-32 px-4 py-3 font-medium">Date</th>
            <th scope="col" className="w-40 px-4 py-3 font-medium">Author</th>
            <th scope="col" className="px-4 py-3 font-medium">Subject</th>
            <th scope="col" className="w-36 px-4 py-3 font-medium">Refs</th>
            <th scope="col" className="w-32 px-4 py-3 font-medium">Parents</th>
          </tr>
        </thead>
        <tbody>
          {commits.map((commit) => {
            const isSelected = commit.sha === selected;
            return (
              <tr key={commit.sha} aria-selected={isSelected} className="group border-b border-border-subtle last:border-0 hover:bg-surface-2 aria-selected:bg-surface-3">
                <td className="px-4 py-3 align-top">
                  <button type="button" onClick={() => void copyAndSelect(commit)} className="rounded-control font-mono text-[13px] text-accent hover:text-accent-strong" title={`Copy full commit SHA ${commit.sha}`}>
                    {shortSha(commit.sha)}<span className="sr-only">, copy full SHA</span>
                  </button>
                </td>
                <td className="numeric whitespace-nowrap px-4 py-3 align-top text-[13px] text-text-tertiary">
                  <time
                    dateTime={commit.committedAt ?? commit.authoredAt}
                    title={
                      commit.committedAt && commit.committedAt !== commit.authoredAt
                        ? `Committed ${formatCommitDate(commit.committedAt)}; authored ${formatCommitDate(commit.authoredAt)}`
                        : undefined
                    }
                  >
                    {formatCommitDate(commit.committedAt ?? commit.authoredAt)}
                  </time>
                </td>
                <td className="px-4 py-3 align-top text-[13px] text-text-secondary">{commit.authorName}</td>
                <td className="px-4 py-3 align-top">
                  <button type="button" onClick={() => selectCommit(commit.sha)} className="rounded-control text-left text-[13px] font-medium text-text-primary group-hover:text-accent-strong">{commit.subject}</button>
                  {(commit.isMerge || commit.isRevert) && (
                    <span className="mt-1 flex flex-wrap gap-1">
                      {commit.isMerge && <StatusPill>merge</StatusPill>}
                      {commit.isRevert && <StatusPill tone="warning">revert prefix</StatusPill>}
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 align-top">
                  <div className="flex flex-wrap gap-1">{commit.refs.length ? commit.refs.map((ref) => <span key={ref} className="rounded-chip border border-border-strong bg-surface-2 px-2 text-[11px] text-text-secondary">{ref}</span>) : <span className="text-text-tertiary">—</span>}</div>
                </td>
                <td className="px-4 py-3 align-top">
                  {commit.parents.length ? <div className="flex flex-wrap gap-2">{commit.parents.map((parent) => <button type="button" key={parent} onClick={() => selectCommit(parent)} className="rounded-control font-mono text-[12px] text-text-secondary underline decoration-border-strong underline-offset-4 hover:text-text-primary">{shortSha(parent)}</button>)}</div> : <span className="text-[12px] text-text-tertiary">root</span>}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
