"use client";

import { useEffect } from "react";

export default function ErrorBoundary({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("GitTime route failed", { name: error.name, digest: error.digest });
  }, [error]);

  return (
    <main className="grid min-h-screen place-items-center bg-surface-0 px-6 text-text-primary">
      <section className="w-full max-w-lg rounded-panel border border-border-subtle bg-surface-1 p-8 shadow-soft">
        <p className="text-[11px] uppercase tracking-wider text-danger">Connection interrupted</p>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight">The repository data did not load</h1>
        <p className="mt-3 text-[13px] leading-[20px] text-text-secondary">
          GitTime keeps API failures visible instead of replacing them with preview data. Your
          repository and ingest state were not changed.
        </p>
        <button
          type="button"
          onClick={reset}
          className="mt-6 min-h-11 rounded-card bg-text-primary px-5 text-[13px] font-semibold text-surface-0 hover:opacity-90 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          Try again
        </button>
      </section>
    </main>
  );
}
