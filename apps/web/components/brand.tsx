import Link from "next/link";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/" className="inline-flex items-center gap-2 rounded-control font-semibold tracking-tight text-text-primary">
      <span aria-hidden="true" className="grid size-7 place-items-center rounded-card border border-border-strong bg-surface-2 font-mono text-xs text-accent">GT</span>
      {!compact && <span>GitTime</span>}
    </Link>
  );
}
