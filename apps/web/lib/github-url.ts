export type GitHubRepository = { owner: string; repo: string };

const repositoryPart = /^[A-Za-z0-9_.-]+$/;

export function parsePublicGitHubUrl(value: string): GitHubRepository | null {
  try {
    const url = new URL(value.trim());
    if (url.protocol !== "https:" || url.hostname.toLowerCase() !== "github.com") return null;
    if (url.username || url.password || url.search || url.hash || url.port) return null;

    const parts = url.pathname.replace(/\/$/, "").split("/").filter(Boolean);
    if (parts.length !== 2) return null;

    const owner = parts[0];
    const repo = parts[1]?.replace(/\.git$/, "");
    if (!owner || !repo || !repositoryPart.test(owner) || !repositoryPart.test(repo)) return null;

    return { owner, repo };
  } catch {
    return null;
  }
}
