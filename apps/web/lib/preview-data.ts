import type { Commit, CommitDetail, CommitLookup, CommitPage, IngestStatus } from "@/lib/types";

const previewCommits = [
  {
    sha: "9f42d7c80e1763988b74642ba970eeebd9a8b714",
    authoredAt: "2026-12-02T16:42:00Z",
    authorName: "Mira Chen",
    authorLogin: "mirachen",
    subject: "Define the public ingestion implementation contract",
    parents: ["10e2f8152f8dd85f214499da90e3cf4ba9435e6a"],
    refs: ["HEAD", "main"],
    isMerge: false,
    isRevert: false,
  },
  {
    sha: "10e2f8152f8dd85f214499da90e3cf4ba9435e6a",
    authoredAt: "2026-12-02T15:18:00Z",
    authorName: "Jon Bell",
    authorLogin: "jonbell",
    subject: "Document public-first repository boundaries",
    parents: ["a4c9137a84c3f475bc76a45c9cdab59a04288cca"],
    refs: [],
    isMerge: false,
    isRevert: false,
  },
  {
    sha: "a4c9137a84c3f475bc76a45c9cdab59a04288cca",
    authoredAt: "2026-12-02T13:05:00Z",
    authorName: "Mira Chen",
    authorLogin: "mirachen",
    subject: "Specify accessible commit DAG layout",
    parents: ["b83f119bb718863b8897da880854321bfbac3027"],
    refs: ["design/commit-dag"],
  },
  {
    sha: "b83f119bb718863b8897da880854321bfbac3027",
    authoredAt: "2026-12-02T11:29:00Z",
    authorName: "Ari Okafor",
    authorLogin: "ariokafor",
    subject: "Set evidence citation format",
    parents: ["fb70c35c488eb3f8700150eb83a8e6d554fcf6d8"],
    refs: [],
  },
  {
    sha: "fb70c35c488eb3f8700150eb83a8e6d554fcf6d8",
    authoredAt: "2026-12-02T09:52:00Z",
    authorName: "Jon Bell",
    authorLogin: "jonbell",
    subject: "Choose bring-your-own-key security model",
    parents: ["3bf14ca8d4b10b87a6d11f06b1fe04f0254e197e"],
    refs: ["design/byok"],
  },
  {
    sha: "3bf14ca8d4b10b87a6d11f06b1fe04f0254e197e",
    authoredAt: "2026-12-01T20:14:00Z",
    authorName: "Ari Okafor",
    authorLogin: "ariokafor",
    subject: "Establish the dark-first frontend system",
    parents: ["74c1a9d062948c2ccdfc23f4f00d58fbc431f37a"],
    refs: [],
  },
  {
    sha: "74c1a9d062948c2ccdfc23f4f00d58fbc431f37a",
    authoredAt: "2026-12-01T18:03:00Z",
    authorName: "Mira Chen",
    authorLogin: "mirachen",
    subject: "Record the initial GitTime blueprint",
    parents: [],
    refs: ["v0.1.0"],
  },
] satisfies CommitPage["commits"];

export function getPreviewCommits(owner: string, name: string): CommitPage {
  return {
    repository: { owner, name, defaultBranch: "main", visibility: "public" },
    commits: previewCommits,
    total: previewCommits.length,
    isComplete: false,
    source: "preview",
    message: "The API is not connected. Showing a curated preview so you can inspect the timeline experience.",
  };
}

export function getPreviewIngest(owner: string, name: string): IngestStatus {
  return {
    repository: { owner, name, defaultBranch: "main", visibility: "public" },
    jobId: "preview-job",
    requestedHead: "main",
    commitsAvailable: previewCommits.length,
    timelineReady: true,
    engine: {
      engine: "e1_git",
      state: "running",
      completed: 3500,
      discovered: 5000,
      message: "Commit facts are available while the remaining history is ingested.",
    },
    source: "preview",
    updatedAt: "2026-12-02T16:45:00Z",
  };
}


function previewDetail(owner: string, name: string, commit: Commit): CommitDetail {
  return {
    repository: { owner, name, defaultBranch: "main", visibility: "public" },
    sha: commit.sha,
    authoredAt: commit.authoredAt,
    committedAt: commit.committedAt ?? commit.authoredAt,
    authorName: commit.authorName,
    subject: commit.subject,
    body: "",
    bodyTruncated: false,
    parents: commit.parents,
    refs: commit.refs,
    isMerge: commit.isMerge ?? false,
    isRevert: commit.isRevert ?? false,
    reachable: true,
    fileChanges: [],
    fileChangeTotal: 0,
    evidence: [],
    evidenceConfidence: "low",
    source: "preview",
  };
}

export function getPreviewCommit(owner: string, name: string, sha: string): CommitLookup {
  const needle = sha.toLowerCase();
  if (!/^[0-9a-f]{7,40}$/.test(needle)) return { status: "invalid" };
  const matches = previewCommits.filter((commit) => commit.sha.startsWith(needle));
  if (matches.length === 0) return { status: "missing" };
  const exact = matches.find((commit) => commit.sha === needle);
  if (!exact && matches.length > 1) return { status: "ambiguous" };
  const commit = exact ?? matches[0];
  if (!commit) return { status: "missing" };
  return { status: "found", detail: previewDetail(owner, name, commit) };
}
