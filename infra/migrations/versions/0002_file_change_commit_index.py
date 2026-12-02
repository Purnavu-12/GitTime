"""Index file changes by the commit they belong to.

Revision ID: 0002_file_change_commit
Revises: 0001_public_ingestion
Create Date: 2026-12-02
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_file_change_commit"
down_revision: str | None = "0001_public_ingestion"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Ingestion remains available while PostgreSQL scans existing file-change rows.
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY ix_file_change_commit "
            "ON file_changes (org_id, repo_id, commit_oid)"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS ix_file_change_commit")
