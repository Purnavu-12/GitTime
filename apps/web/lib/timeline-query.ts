import type { TimelineFilters } from "@/lib/types";

export const COMMIT_PAGE_SIZE = 100;

export function timelineHref(
  basePath: string,
  filters: TimelineFilters,
  patch: Partial<TimelineFilters> = {},
): string {
  const next = { ...filters, ...patch };
  const params = new URLSearchParams();
  if (next.q) params.set("q", next.q);
  if (next.author) params.set("author", next.author);
  if (next.selected) params.set("selected", next.selected);
  if (next.cursor) params.set("cursor", next.cursor);
  const query = params.toString();
  return query ? `${basePath}?${query}` : basePath;
}
