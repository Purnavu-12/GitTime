"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { intakeRepository } from "@/lib/api";
import { parsePublicGitHubUrl } from "@/lib/github-url";

export function RepositoryIntake() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const repository = parsePublicGitHubUrl(url);
    if (!repository) {
      setError("Enter a public repository URL in the form https://github.com/owner/repository.");
      return;
    }

    setError("");
    setIsSubmitting(true);
    try {
      const result = await intakeRepository(url.trim());
      router.push(`/r/${encodeURIComponent(result.owner)}/${encodeURIComponent(result.repo)}/ingest`);
    } catch {
      if (process.env.NEXT_PUBLIC_ENABLE_PREVIEW === "true") {
        router.push(
          `/r/${encodeURIComponent(repository.owner)}/${encodeURIComponent(repository.repo)}/ingest?preview=1`,
        );
        return;
      }
      setError("GitTime could not start this ingest. Check the API connection and try again.");
      setIsSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="w-full" aria-describedby="repo-help repo-error">
      <label htmlFor="repository-url" className="mb-2 block text-[13px] font-medium text-text-primary">Public GitHub repository</label>
      <div className="flex flex-col gap-2 rounded-panel border border-border-strong bg-surface-1 p-2 shadow-soft sm:flex-row">
        <input
          id="repository-url"
          name="repository-url"
          type="url"
          inputMode="url"
          autoComplete="url"
          spellCheck={false}
          placeholder="https://github.com/owner/repository"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          className="min-h-12 min-w-0 flex-1 rounded-card border border-transparent bg-surface-0 px-4 font-mono text-[13px] text-text-primary placeholder:text-text-tertiary focus:border-accent focus:outline-none"
        />
        <button
          type="submit"
          disabled={isSubmitting}
          className="min-h-12 shrink-0 rounded-card bg-text-primary px-5 font-semibold text-surface-0 hover:opacity-90 disabled:cursor-wait disabled:opacity-60"
        >
          {isSubmitting ? "Opening history…" : "Explore history"}
        </button>
      </div>
      <div className="mt-3 flex min-h-5 flex-wrap items-center justify-between gap-2 text-[13px] text-text-tertiary">
        <p id="repo-help">Public repositories only. No account or API key required.</p>
        {error && <p id="repo-error" role="alert" className="text-danger">{error}</p>}
      </div>
    </form>
  );
}
