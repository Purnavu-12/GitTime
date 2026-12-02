import Link from "next/link";
import type { ReactNode } from "react";
import { Brand } from "@/components/brand";

export function AppShell({ owner, repo, section, children, evidence }: { owner: string; repo: string; section: "ingest" | "timeline"; children: ReactNode; evidence: ReactNode }) {
  const base = `/r/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`;
  return (
    <div className="min-h-screen bg-surface-0">
      <header className="sticky top-0 z-20 flex h-12 items-center gap-4 border-b border-border-subtle bg-surface-0 px-4">
        <Brand compact />
        <span aria-hidden="true" className="text-text-tertiary">/</span>
        <Link href={`${base}/timeline`} className="min-w-0 truncate rounded-control font-mono text-[13px] text-text-secondary hover:text-text-primary">
          {owner} / <span className="text-text-primary">{repo}</span>
        </Link>
        <nav aria-label="Repository" className="ml-auto flex h-full items-center gap-1">
          <Link href={`${base}/timeline`} aria-current={section === "timeline" ? "page" : undefined} className="grid h-full place-items-center border-b-2 border-transparent px-3 text-[13px] text-text-secondary hover:text-text-primary aria-[current=page]:border-accent aria-[current=page]:text-text-primary">Timeline</Link>
          <Link href={`${base}/ingest`} aria-current={section === "ingest" ? "page" : undefined} className="grid h-full place-items-center border-b-2 border-transparent px-3 text-[13px] text-text-secondary hover:text-text-primary aria-[current=page]:border-accent aria-[current=page]:text-text-primary">Ingest</Link>
        </nav>
      </header>

      <div className="flex h-10 items-center gap-3 border-b border-border-subtle bg-surface-1 px-4 text-[11px] text-text-tertiary" aria-label="Repository time range">
        <span className="font-mono uppercase tracking-wider">All history</span>
        <div className="h-px flex-1 bg-border-subtle" aria-hidden="true"><span className="mx-auto block size-2 -translate-y-1/2 rounded-chip border border-accent bg-surface-1" /></div>
        <span className="numeric">oldest</span><span aria-hidden="true">→</span><span className="numeric">now</span>
      </div>

      <div className="grid min-h-[calc(100vh-5.5rem)] lg:grid-cols-[16.25rem_minmax(0,1fr)] xl:grid-cols-[16.25rem_minmax(0,1fr)_23.75rem]">
        <aside className="hidden border-r border-border-subtle bg-surface-1/30 p-4 lg:block">
          <p className="text-[11px] font-medium uppercase tracking-wider text-text-tertiary">Repository</p>
          <dl className="mt-4 space-y-3 text-[13px]">
            <div><dt className="text-text-tertiary">Provider</dt><dd className="mt-0.5 text-text-secondary">GitHub</dd></div>
            <div><dt className="text-text-tertiary">Visibility</dt><dd className="mt-0.5 text-text-secondary">Public</dd></div>
            <div><dt className="text-text-tertiary">Scope</dt><dd className="mt-0.5 text-text-secondary">Commit history</dd></div>
          </dl>
          <div className="mt-8 border-t border-border-subtle pt-4 text-[12px] leading-[18px] text-text-tertiary">URL-owned filters keep this view reproducible when shared.</div>
        </aside>
        <main className="min-w-0 p-4 sm:p-6 lg:p-8">{children}</main>
        <aside className="border-t border-border-subtle bg-surface-1/30 p-5 xl:border-l xl:border-t-0">{evidence}</aside>
      </div>
    </div>
  );
}
