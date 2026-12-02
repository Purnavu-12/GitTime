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
};

export type CommitPage = {
  repository: RepositoryIdentity;
  commits: Commit[];
  authors?: string[];
  total: number;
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
};
