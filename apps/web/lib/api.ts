import { getPreviewCommit, getPreviewCommits, getPreviewIngest } from "@/lib/preview-data";
import type { CommitDetail, CommitLookup, CommitPage, DataSource, IngestStatus, IntakeResult, TimelineFilters } from "@/lib/types";
import { COMMIT_PAGE_SIZE } from "@/lib/timeline-query";

const apiUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
const previewEnabled = process.env.NEXT_PUBLIC_ENABLE_PREVIEW === "true";
const requestTimeoutMs = 2500;

export class ApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (!apiUrl) throw new ApiError("NEXT_PUBLIC_API_URL is not configured");

  const response = await fetch(`${apiUrl}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    signal: AbortSignal.timeout(requestTimeoutMs),
  });
  if (!response.ok) throw new ApiError(`GitTime API returned ${response.status}`, response.status);
  return (await response.json()) as T;
}

export async function intakeRepository(url: string): Promise<IntakeResult> {
  return request<IntakeResult>("/v1/repositories/intake", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function getIngestStatus(owner: string, repo: string): Promise<IngestStatus> {
  if (!apiUrl) {
    if (previewEnabled) return getPreviewIngest(owner, repo);
    throw new ApiError("NEXT_PUBLIC_API_URL is not configured");
  }
  try {
    const status = await request<IngestStatus>(
      `/v1/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/ingest`,
      { cache: "no-store" },
    );
    return { ...status, source: "api" };
  } catch (error) {
    if (previewEnabled) return getPreviewIngest(owner, repo);
    throw error;
  }
}

export async function getCommits(
  owner: string,
  repo: string,
  filters: Pick<TimelineFilters, "q" | "author" | "cursor">,
): Promise<CommitPage> {
  if (!apiUrl) {
    if (previewEnabled) return getPreviewCommits(owner, repo);
    throw new ApiError("NEXT_PUBLIC_API_URL is not configured");
  }
  const query = new URLSearchParams();
  if (filters.q) query.set("q", filters.q);
  if (filters.author) query.set("author", filters.author);
  if (filters.cursor) query.set("cursor", filters.cursor);
  query.set("limit", String(COMMIT_PAGE_SIZE));
  const suffix = query.size ? `?${query}` : "";
  try {
    const page = await request<CommitPage>(
      `/v1/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/commits${suffix}`,
      { next: { revalidate: 30 } },
    );
    return { ...page, source: "api" };
  } catch (error) {
    if (previewEnabled) return getPreviewCommits(owner, repo);
    throw error;
  }
}

export async function getCommit(
  owner: string,
  repo: string,
  sha: string,
  source: DataSource,
): Promise<CommitLookup> {
  if (!/^[0-9a-f]{7,40}$/i.test(sha)) return { status: "invalid" };
  if (source === "preview") return getPreviewCommit(owner, repo, sha);
  if (!apiUrl) throw new ApiError("NEXT_PUBLIC_API_URL is not configured");
  try {
    const detail = await request<Omit<CommitDetail, "source">>(
      `/v1/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/commits/${encodeURIComponent(sha)}`,
      { cache: "no-store" },
    );
    return { status: "found", detail: { ...detail, source: "api" } };
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return { status: "missing" };
    if (error instanceof ApiError && error.status === 409) return { status: "ambiguous" };
    if (error instanceof ApiError && error.status === 422) return { status: "invalid" };
    throw error;
  }
}
