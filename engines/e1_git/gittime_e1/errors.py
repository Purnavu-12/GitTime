class GitIngestionError(RuntimeError):
    """Base error for one E1 run."""


class RepositoryUnavailable(GitIngestionError):
    pass


class CommitLimitExceeded(GitIngestionError):
    pass
