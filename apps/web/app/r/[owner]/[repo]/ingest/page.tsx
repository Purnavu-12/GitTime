import type { Metadata } from "next";
import Link from "next/link";
import { AppShell } from "@/components/app-shell";
import { EvidenceRail } from "@/components/evidence-rail";
import { Notice } from "@/components/notice";
import { StatusPill } from "@/components/status-pill";
import { getIngestStatus } from "@/lib/api";
import { compactNumber } from "@/lib/format";

type PageProps = { params: Promise<{ owner: string; repo: string }> };

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { owner, repo } = await params;
  return { title: `${owner}/${repo} ingest` };
}

function stateLabel(state: "queued" | "running" | "ready" | "failed"): string {
  if (state === "ready") return "Ready";
  if (state === "running") return "In progress";
  if (state === "queued") return "Queued";
  return "Needs attention";
}

async function IngestPage({ params }: PageProps) {
  const { owner, repo } = await params;
  const status = await getIngestStatus(owner, repo);
  const timelinePath = `/r/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/timeline`;
  const tone = status.engine.state === "ready" ? "success" : status.engine.state === "failed" ? "warning" : "accent";

  return (
    <AppShell owner={owner} repo={repo} section="ingest" evidence={<EvidenceRail />}>
      <div className="mx-auto max-w-4xl space-y-6">
        <header>
          <div className="flex flex-wrap items-center gap-2"><p className="text-[11px] uppercase tracking-wider text-text-tertiary">Repository intake</p>{status.source === "preview" && <StatusPill tone="accent">Preview data</StatusPill>}</div>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">Building the commit record</h1>
          <p className="mt-2 max-w-2xl text-[13px] leading-[20px] text-text-secondary">GitTime persists history in resumable batches. Durable commits become browsable before the full repository finishes.</p>
        </header>

        {status.source === "preview" && <Notice title="API not connected">This is a curated progress state. Connect <code className="font-mono text-accent">NEXT_PUBLIC_API_URL</code> to start or monitor a real ingest.</Notice>}

        <section className="rounded-panel border border-border-subtle bg-surface-1 shadow-soft">
          <div className="flex flex-col justify-between gap-4 border-b border-border-subtle p-5 sm:flex-row sm:items-start">
            <div>
              <p className="font-mono text-[13px] text-text-secondary">{status.repository.owner}/{status.repository.name}</p>
              <p className="mt-1 text-[12px] text-text-tertiary">Requested head: {status.requestedHead}</p>
            </div>
            <StatusPill tone={tone}>{stateLabel(status.engine.state)}</StatusPill>
          </div>

          <div className="p-5 sm:p-6">
            <div className="flex items-baseline justify-between gap-4">
              <div><h2 className="font-medium">Git facts</h2><p className="mt-1 font-mono text-[11px] text-text-tertiary">e1_git</p></div>
              <p className="numeric text-[13px] text-text-secondary">{compactNumber(status.engine.completed)}{status.engine.discovered ? ` / ${compactNumber(status.engine.discovered)}` : ""} commits</p>
            </div>
            {status.engine.discovered ? <progress className="mt-5 h-2 w-full overflow-hidden rounded-chip accent-accent" max={status.engine.discovered} value={status.engine.completed}>Commit ingestion progress</progress> : <div className="mt-5 h-2 rounded-chip bg-surface-3" aria-label="Commit discovery in progress" />}
            <p className="mt-4 text-[13px] leading-[20px] text-text-secondary">{status.engine.message ?? "Walking commits, parent links, refs, and author identities."}</p>
          </div>
        </section>

        <section className="grid gap-4 sm:grid-cols-2">
          <article className="rounded-panel border border-border-subtle bg-surface-1 p-5">
            <p className="text-[11px] uppercase tracking-wider text-text-tertiary">Available now</p>
            <p className="numeric mt-3 text-3xl font-semibold tracking-tight">{compactNumber(status.commitsAvailable)}</p>
            <p className="mt-1 text-[13px] text-text-secondary">durable commit records</p>
          </article>
          <article className="rounded-panel border border-border-subtle bg-surface-1 p-5">
            <p className="text-[11px] uppercase tracking-wider text-text-tertiary">Timeline</p>
            <p className="mt-3 text-base font-semibold">{status.timelineReady ? "Ready to browse" : "Waiting for the first batch"}</p>
            <p className="mt-1 text-[13px] text-text-secondary">Partial results are labeled and remain useful.</p>
          </article>
        </section>

        {status.engine.state === "failed" ? <Notice title="Git ingestion stopped">The commits already persisted remain available. Retry is scoped to the git engine and does not blank the timeline.</Notice> : null}

        <div className="flex flex-wrap items-center gap-3">
          {status.timelineReady ? (
            <Link href={timelinePath} className="rounded-card bg-text-primary px-5 py-3 text-[13px] font-semibold text-surface-0 hover:opacity-90">Browse available commits</Link>
          ) : (
            <span className="rounded-card border border-border-strong px-5 py-3 text-[13px] font-semibold text-text-tertiary" aria-live="polite">Timeline waiting for commits</span>
          )}
          <p className="text-[12px] text-text-tertiary">Last status: <time dateTime={status.updatedAt}>{new Date(status.updatedAt).toLocaleString("en", { timeZone: "UTC" })} UTC</time></p>
        </div>
      </div>
    </AppShell>
  );
}

export default IngestPage;
