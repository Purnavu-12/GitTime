import type { ReactNode } from "react";

type Tone = "neutral" | "accent" | "success" | "warning";

const tones: Record<Tone, string> = {
  neutral: "border-border-strong bg-surface-2 text-text-secondary",
  accent: "border-accent/40 bg-accent-muted text-accent-strong",
  success: "border-success/40 bg-success/10 text-success",
  warning: "border-warning/40 bg-warning/10 text-warning",
};

export function StatusPill({ children, tone = "neutral" }: { children: ReactNode; tone?: Tone }) {
  return <span className={`inline-flex items-center rounded-chip border px-2 py-0.5 text-[11px] leading-4 tracking-wide ${tones[tone]}`}>{children}</span>;
}
