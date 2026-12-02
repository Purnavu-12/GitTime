import Link from "next/link";

export function TimelineFilters({ q, author, selected, authors, basePath }: { q: string; author: string; selected: string; authors: string[]; basePath: string }) {
  return (
    <form method="get" action={basePath} className="grid gap-3 rounded-panel border border-border-subtle bg-surface-1 p-3 sm:grid-cols-[minmax(0,1fr)_12rem_auto]" role="search">
      <div>
        <label htmlFor="q" className="sr-only">Search commit subjects and SHAs</label>
        <input id="q" name="q" defaultValue={q} placeholder="Search subject or SHA…" className="h-10 w-full rounded-card border border-border-strong bg-surface-0 px-3 text-[13px] text-text-primary placeholder:text-text-tertiary focus:border-accent focus:outline-none" />
        {selected ? <input type="hidden" name="selected" value={selected} /> : null}
      </div>
      <div>
        <label htmlFor="author" className="sr-only">Filter by author</label>
        <select id="author" name="author" defaultValue={author} className="h-10 w-full rounded-card border border-border-strong bg-surface-0 px-3 text-[13px] text-text-secondary focus:border-accent focus:outline-none">
          <option value="">All authors</option>
          {authors.map((name) => <option key={name} value={name}>{name}</option>)}
        </select>
      </div>
      <div className="flex gap-2">
        <button type="submit" className="h-10 rounded-card bg-text-primary px-4 text-[13px] font-semibold text-surface-0 hover:opacity-90">Apply</button>
        {(q || author) && <Link href={basePath} className="grid h-10 place-items-center rounded-card px-3 text-[13px] text-text-secondary hover:bg-surface-2 hover:text-text-primary">Clear</Link>}
      </div>
    </form>
  );
}
