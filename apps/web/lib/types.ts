export type DataSource = "api" | "preview";

export type RepositoryIdentity = {
  owner: string;
  name: string;
  defaultBranch: string;
  visibility: "public";
};

export type Commit = {
  sha: string;
  authoredAt: string;
  committedAt?: string;
  authorName: string;
  authorLogin?: string;
  subject: string;
  parents: string[];
  refs: string[];
  isMerge?: boolean;
  isRevert?: boolean;
};

export type CommitPage = {
  repository: RepositoryIdentity;
  commits: Commit[];
  authors?: string[];
  total: number;
  nextCursor?: string | null;
  isComplete: boolean;
  source: DataSource;
  message?: string;
};

export type EngineProgress = {
  engine: "e1_git";
  state: "queued" | "running" | "ready" | "failed";
  completed: number;
  discovered: number | null;
  message?: string;
};

export type IngestStatus = {
  repository: RepositoryIdentity;
  jobId: string;
  requestedHead: string;
  commitsAvailable: number;
  timelineReady: boolean;
  engine: EngineProgress;
  source: DataSource;
  updatedAt: string;
};

export type IntakeResult = {
  owner: string;
  repo: string;
  jobId: string;
};

export type TimelineFilters = {
  q: string;
  author: string;
  selected: string;
  cursor: string;
};

export type EvidenceWeight = "direct" | "corroborating" | "circumstantial";
export type EvidenceConfidence = "high" | "medium" | "low";
export type EvidenceKind =
  | "commit"
  | "diff_hunk"
  | "pr"
  | "pr_comment"
  | "issue"
  | "issue_comment"
  | "doc"
  | "symbol"
  | "release"
  | "metric";

export type EvidenceRef = {
  id: string;
  kind: EvidenceKind;
  locator: string;
  excerpt: string;
  excerptHash: string;
  weight: EvidenceWeight;
  url: string;
};

export type FileChange = {
  status: string;
  oldPath: string | null;
  newPath: string | null;
  additions: number;
  deletions: number;
  similarity: number | null;
  url: string;
};

export type CommitDetail = {
  repository: RepositoryIdentity;
  sha: string;
  authoredAt: string;
  committedAt: string;
  authorName: string;
  subject: string;
  body: string;
  bodyTruncated: boolean;
  parents: string[];
  refs: string[];
  isMerge: boolean;
  isRevert: boolean;
  reachable: boolean;
  fileChanges: FileChange[];
  fileChangeTotal: number;
  evidence: EvidenceRef[];
  evidenceConfidence: EvidenceConfidence;
  source: DataSource;
};

export type CommitLookup =
  | { status: "found"; detail: CommitDetail }
  | { status: "missing" }
  | { status: "ambiguous" }
  | { status: "invalid" }
  | { status: "unavailable" };
