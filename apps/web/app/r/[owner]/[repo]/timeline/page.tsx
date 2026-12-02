import type { Metadata } from "next";
import Link from "next/link";
import { AppShell } from "@/components/app-shell";
import { EvidenceRail } from "@/components/evidence-rail";
import { Notice } from "@/components/notice";
import { StatusPill } from "@/components/status-pill";
import { TimelineFilters } from "@/components/timeline-filters";
import { TimelineTable } from "@/components/timeline-table";
import { getCommit, getCommits } from "@/lib/api";
import { timelineHref } from "@/lib/timeline-query";
import type { Commit, CommitLookup, TimelineFilters as Filters } from "@/lib/types";

type PageProps = {
  params: Promise<{ owner: string; repo: string }>;
  searchParams: Promise<{
    q?: string | string[];
    author?: string | string[];
    selected?: string | string[];
    cursor?: string | string[];
  }>;
};

function first(value: string | string[] | undefined): string {
  return typeof value === "string" ? value : value?.[0] ?? "";
}

function matches(commit: Commit, filters: Filters): boolean {
  const query = filters.q.toLocaleLowerCase();
  const matchesQuery = !query || commit.subject.toLocaleLowerCase().includes(query) || commit.sha.toLocaleLowerCase().startsWith(query);
  const matchesAuthor = !filters.author || commit.authorName === filters.author;
  return matchesQuery && matchesAuthor;
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { owner, repo } = await params;
  return { title: `${owner}/${repo} timeline` };
}

async function TimelinePage({ params, searchParams }: PageProps) {
  const [{ owner, repo }, rawFilters] = await Promise.all([params, searchParams]);
  const filters: Filters = {
    q: first(rawFilters.q).trim(),
    author: first(rawFilters.author).trim(),
    selected: first(rawFilters.selected).trim(),
    cursor: first(rawFilters.cursor).trim(),
  };
  const data = await getCommits(owner, repo, filters);
  const lookup = filters.selected
    ? await getCommit(owner, repo, filters.selected, data.source).catch(
        (): CommitLookup => ({ status: "unavailable" }),
      )
    : null;
  const commits = data.source === "preview"
    ? data.commits.filter((commit) => matches(commit, filters))
    : data.commits;
  const total = data.source === "preview" ? commits.length : data.total;
  const authors = data.authors ?? [...new Set(data.commits.map((commit) => commit.authorName))].sort();
  const selectedSha = lookup?.status === "found" ? lookup.detail.sha : "";
  const onPage = selectedSha !== "" && commits.some((commit) => commit.sha === selectedSha);
  const basePath = `/r/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/timeline`;

  return (
    <AppShell
      owner={owner}
      repo={repo}
      section="timeline"
      evidence={
        <EvidenceRail
          lookup={lookup}
          onPage={onPage}
          parentHref={(sha) => timelineHref(basePath, filters, { selected: sha })}
        />
      }
    >
      <div className="mx-auto max-w-6xl space-y-5">
        <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <div className="flex items-center gap-2">
              <p className="text-[11px] uppercase tracking-wider text-text-tertiary">Commit history</p>
              {data.source === "preview" && <StatusPill tone="accent">Preview data</StatusPill>}
            </div>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">Timeline</h1>
            <p className="mt-2 text-[13px] text-text-secondary">
              Newest first. Press <kbd className="rounded-control border border-border-strong bg-surface-2 px-1.5 font-mono text-[11px]">J</kbd> or <kbd className="rounded-control border border-border-strong bg-surface-2 px-1.5 font-mono text-[11px]">K</kbd> to move selection.
            </p>
          </div>
          <p className="numeric text-[13px] text-text-tertiary">Showing {commits.length} of {total} matching commits</p>
        </header>

        {data.message && <Notice title="Preview mode">{data.message}</Notice>}
        {!data.isComplete && data.source === "api" && (
          <Notice title="History is still arriving">This table shows durable commits already available. Stable cursors prevent newly arriving rows from shifting this page.</Notice>
        )}
        <TimelineFilters q={filters.q} author={filters.author} selected={filters.selected} authors={authors} basePath={basePath} />

        {commits.length ? (
          <TimelineTable commits={commits} selected={selectedSha} />
        ) : (
          <section className="rounded-panel border border-border-subtle bg-surface-1 px-6 py-16 text-center">
            <h2 className="text-base font-semibold">{filters.cursor ? "No older commits remain" : "No commits match these filters"}</h2>
            <p className="mx-auto mt-2 max-w-md text-[13px] text-text-secondary">
              {filters.cursor
                ? "Return to the newest matching commits."
                : "Try a shorter subject or SHA search, choose another author, or clear the filters. Incomplete ingestion can also limit results."}
            </p>
          </section>
        )}

        {(filters.cursor || data.nextCursor) && (
          <nav aria-label="Commit pages" className="flex items-center justify-between gap-3">
            {filters.cursor ? (
              <Link href={timelineHref(basePath, filters, { cursor: "" })} className="rounded-card border border-border-strong px-4 py-2 text-[13px] text-text-secondary hover:text-text-primary">Back to newest</Link>
            ) : <span />}
            {data.nextCursor ? (
              <Link href={timelineHref(basePath, filters, { cursor: data.nextCursor })} className="rounded-card border border-border-strong px-4 py-2 text-[13px] text-text-secondary hover:text-text-primary">Older</Link>
            ) : <span />}
          </nav>
        )}
      </div>
    </AppShell>
  );
}

export default TimelinePage;
