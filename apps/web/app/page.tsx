import Link from "next/link";
import { Brand } from "@/components/brand";
import { RepositoryIntake } from "@/components/repository-intake";
import { StatusPill } from "@/components/status-pill";

const facts = [
  ["Commit facts", "Authors, timestamps, parents, refs, and messages stay traceable to git."],
  ["Partial by design", "Browse durable commits while the rest of a large repository is still ingesting."],
  ["Deep links", "Search, author filters, and commit selection live in the URL and survive sharing."],
] as const;

function HomePage() {
  return (
    <main className="min-h-screen overflow-hidden bg-surface-0">
      <header className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5 sm:px-8">
        <Brand />
        <div className="flex items-center gap-3">
          <StatusPill tone="accent">Public preview</StatusPill>
          <a href="#how-it-works" className="hidden rounded-control text-[13px] text-text-secondary hover:text-text-primary sm:inline">How it works</a>
        </div>
      </header>

      <section className="mx-auto grid max-w-7xl gap-14 px-5 pb-20 pt-20 sm:px-8 sm:pt-28 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-end lg:gap-20 lg:pb-28 lg:pt-36">
        <div>
          <p className="mb-5 font-mono text-[11px] uppercase tracking-[0.16em] text-accent">Repository history, made legible</p>
          <h1 className="max-w-4xl text-balance text-4xl font-semibold leading-tight tracking-[-0.03em] text-text-primary sm:text-6xl lg:text-7xl">
            Understand why the code exists.
          </h1>
          <p className="mt-6 max-w-2xl text-balance text-base leading-7 text-text-secondary sm:text-lg sm:leading-8">
            GitTime turns a public repository&apos;s commit history into a searchable record you can inspect, filter, and share without surrendering a credential.
          </p>
          <div className="mt-10 max-w-3xl"><RepositoryIntake /></div>
        </div>

        <aside className="rounded-panel border border-border-subtle bg-surface-1 p-5 shadow-soft" aria-label="Timeline preview">
          <div className="flex items-center justify-between border-b border-border-subtle pb-4">
            <div>
              <p className="text-[11px] uppercase tracking-wider text-text-tertiary">Latest history</p>
              <p className="mt-1 font-medium">gittime / gittime</p>
            </div>
            <span className="size-2 rounded-chip bg-success" aria-label="Repository ready" />
          </div>
          <ol className="mt-2">
            {[
              ["9f42d7c", "Define public ingestion contract", "2m"],
              ["10e2f81", "Document repository boundaries", "1h"],
              ["a4c9137", "Specify accessible timeline", "3h"],
            ].map(([sha, subject, age]) => (
              <li key={sha} className="grid grid-cols-[4.5rem_1fr_auto] gap-3 border-b border-border-subtle py-3 last:border-0">
                <code className="text-[12px] text-accent">{sha}</code>
                <span className="truncate text-[13px] text-text-secondary">{subject}</span>
                <span className="numeric text-[11px] text-text-tertiary">{age}</span>
              </li>
            ))}
          </ol>
          <Link href="/r/Purnavu-12/GitTime/timeline" className="mt-4 inline-flex rounded-control text-[13px] font-medium text-text-primary underline decoration-border-strong underline-offset-4 hover:decoration-accent">Open the curated preview</Link>
        </aside>
      </section>

      <section id="how-it-works" className="border-t border-border-subtle bg-surface-1/40">
        <div className="mx-auto grid max-w-7xl gap-px px-5 py-8 sm:grid-cols-3 sm:px-8 sm:py-12">
          {facts.map(([title, description], index) => (
            <article key={title} className="border-border-subtle py-6 sm:border-l sm:px-8 sm:first:border-l-0 sm:first:pl-0">
              <p className="font-mono text-[11px] text-text-tertiary">0{index + 1}</p>
              <h2 className="mt-3 text-base font-semibold">{title}</h2>
              <p className="mt-2 text-[13px] leading-[20px] text-text-secondary">{description}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}

export default HomePage;
