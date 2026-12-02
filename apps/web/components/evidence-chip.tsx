"use client";

import { useId, useRef } from "react";
import type { EvidenceRef } from "@/lib/types";

const weightClass = {
  direct: "border-solid bg-accent-muted text-accent-strong",
  corroborating: "border-dashed bg-transparent text-text-secondary",
  circumstantial: "border-dotted text-text-tertiary opacity-70",
} as const;

function chipLabel(evidence: EvidenceRef): string {
  if (evidence.weight === "circumstantial") return "circumstantial";
  if (evidence.weight === "corroborating") return "corroborated";
  if (evidence.kind === "commit") return `stated in ${evidence.locator.slice(0, 7)}`;
  return `stated in ${evidence.kind.replaceAll("_", " ")}`;
}

export function EvidenceChip({ evidence }: { evidence: EvidenceRef }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const label = chipLabel(evidence);
  const prefix = evidence.weight === "circumstantial" ? "~ " : "";

  return (
    <>
      <button
        type="button"
        onClick={() => dialog.current?.showModal()}
        aria-haspopup="dialog"
        className={`inline-flex max-w-full items-center gap-2 rounded-chip border px-2.5 py-1 text-[12px] ${weightClass[evidence.weight]}`}
      >
        <span className="font-mono">{prefix}{evidence.id}</span>
        <span className="truncate">{label}</span>
      </button>
      <dialog
        ref={dialog}
        aria-labelledby={titleId}
        className="m-auto w-[min(32rem,calc(100%-2rem))] rounded-panel border border-border-strong bg-surface-1 p-0 text-text-primary shadow-soft backdrop:bg-surface-0/80"
      >
        <div className="p-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-wider text-accent">{evidence.id} · {evidence.kind.replaceAll("_", " ")}</p>
              <h3 id={titleId} className="mt-2 text-base font-semibold">{label}</h3>
            </div>
            <button type="button" onClick={() => dialog.current?.close()} className="rounded-control px-2 py-1 text-[13px] text-text-secondary hover:bg-surface-2 hover:text-text-primary">Close</button>
          </div>
          <blockquote className="mt-5 border-l border-accent pl-3 text-[13px] leading-[20px] text-text-secondary">
            {evidence.excerpt}
          </blockquote>
          <dl className="mt-5 space-y-2 text-[12px]">
            <div><dt className="text-text-tertiary">Locator</dt><dd className="mt-0.5 break-all font-mono text-text-secondary">{evidence.locator}</dd></div>
            <div><dt className="text-text-tertiary">Weight</dt><dd className="mt-0.5 text-text-secondary">{evidence.weight}</dd></div>
          </dl>
          <a href={evidence.url} target="_blank" rel="noreferrer" className="mt-5 inline-flex rounded-card bg-text-primary px-4 py-2 text-[13px] font-semibold text-surface-0 hover:opacity-90">Open primary source<span className="sr-only"> in a new tab</span></a>
        </div>
      </dialog>
    </>
  );
}
