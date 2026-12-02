import type { ReactNode } from "react";

export function Notice({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-card border border-accent/30 bg-accent-muted/60 px-4 py-3" aria-live="polite">
      <p className="font-medium text-text-primary">{title}</p>
      <div className="mt-1 text-[13px] leading-[18px] text-text-secondary">{children}</div>
    </section>
  );
}
