"""Create the public ingestion foundation.

Revision ID: 0001_public_ingestion
Revises:
Create Date: 2026-12-02
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_public_ingestion"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE_DDL = (
    """CREATE TABLE organizations (
        id UUID PRIMARY KEY, slug VARCHAR(80) NOT NULL UNIQUE,
        kind VARCHAR(20) NOT NULL CONSTRAINT ck_organization_kind
          CHECK (kind IN ('public_corpus', 'tenant')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    """CREATE TABLE purge_tombstones (
        id UUID PRIMARY KEY, org_id UUID NOT NULL, repo_id UUID NOT NULL,
        reason VARCHAR(40) NOT NULL CONSTRAINT ck_purge_reason
          CHECK (reason IN ('organization_deleted', 'visibility_changed', 'legal_privacy')),
        provider_identity JSONB NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    """CREATE TABLE repositories (
        id UUID PRIMARY KEY, org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
        provider VARCHAR(20) NOT NULL CONSTRAINT ck_repository_provider CHECK (provider = 'github'),
        provider_repository_id BIGINT NOT NULL, owner VARCHAR(100) NOT NULL,
        name VARCHAR(100) NOT NULL, clone_url VARCHAR(500) NOT NULL,
        default_branch VARCHAR(255) NOT NULL,
        visibility VARCHAR(20) NOT NULL CONSTRAINT ck_repository_visibility
          CHECK (visibility IN ('public', 'private', 'missing')),
        purge_state VARCHAR(20) NOT NULL CONSTRAINT ck_repository_purge_state
          CHECK (purge_state IN ('active', 'pending', 'purged')),
        license_spdx VARCHAR(80), last_visibility_check_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        CONSTRAINT uq_repository_org_id UNIQUE (org_id, id),
        CONSTRAINT uq_repository_provider_id UNIQUE (provider, provider_repository_id)
    )""",
    "CREATE INDEX ix_repository_org_owner_name ON repositories (org_id, owner, name)",
    """CREATE TABLE actors (
        org_id UUID NOT NULL, repo_id UUID NOT NULL, id UUID NOT NULL,
        display_name VARCHAR(255) NOT NULL, github_login VARCHAR(100),
        CONSTRAINT pk_actor PRIMARY KEY (org_id, repo_id, id),
        CONSTRAINT fk_actor_repository FOREIGN KEY (org_id, repo_id)
          REFERENCES repositories(org_id, id) ON DELETE CASCADE
    )""",
    """CREATE TABLE ingestion_jobs (
        id UUID PRIMARY KEY, org_id UUID NOT NULL, repo_id UUID NOT NULL,
        requested_head VARCHAR(255) NOT NULL, engine_version VARCHAR(80) NOT NULL,
        state VARCHAR(20) NOT NULL CONSTRAINT ck_job_state
          CHECK (state IN ('queued', 'running', 'ready', 'failed')),
        commits_discovered INTEGER, commits_completed INTEGER NOT NULL,
        attempt_count INTEGER NOT NULL, error_code VARCHAR(80), error_detail TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        CONSTRAINT uq_ingestion_job_org_id UNIQUE (org_id, id),
        CONSTRAINT fk_ingestion_job_repository FOREIGN KEY (org_id, repo_id)
          REFERENCES repositories(org_id, id) ON DELETE CASCADE
    )""",
    "CREATE INDEX ix_ingestion_job_repo_state ON ingestion_jobs (org_id, repo_id, state)",
    """CREATE TABLE refs (
        org_id UUID NOT NULL, repo_id UUID NOT NULL, name VARCHAR(500) NOT NULL,
        kind VARCHAR(20) NOT NULL CONSTRAINT ck_ref_kind
          CHECK (kind IN ('branch', 'tag', 'remote')),
        head_oid VARCHAR(80) NOT NULL,
        CONSTRAINT pk_ref PRIMARY KEY (org_id, repo_id, name),
        CONSTRAINT fk_ref_repository FOREIGN KEY (org_id, repo_id)
          REFERENCES repositories(org_id, id) ON DELETE CASCADE
    )""",
    """CREATE TABLE actor_aliases (
        org_id UUID NOT NULL, repo_id UUID NOT NULL, actor_id UUID NOT NULL,
        identity_hash VARCHAR(64) NOT NULL, encrypted_email TEXT,
        CONSTRAINT pk_actor_alias PRIMARY KEY (org_id, repo_id, actor_id, identity_hash),
        CONSTRAINT fk_actor_alias_actor FOREIGN KEY (org_id, repo_id, actor_id)
          REFERENCES actors(org_id, repo_id, id) ON DELETE CASCADE
    )""",
    """CREATE TABLE commits (
        org_id UUID NOT NULL, repo_id UUID NOT NULL, oid VARCHAR(80) NOT NULL,
        tree_oid VARCHAR(80) NOT NULL, author_id UUID, author_name VARCHAR(255) NOT NULL,
        committer_name VARCHAR(255) NOT NULL, authored_at TIMESTAMPTZ NOT NULL,
        committed_at TIMESTAMPTZ NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
        is_merge BOOLEAN NOT NULL, is_revert BOOLEAN NOT NULL, reachable BOOLEAN NOT NULL,
        CONSTRAINT pk_commit PRIMARY KEY (org_id, repo_id, oid),
        CONSTRAINT fk_commit_repository FOREIGN KEY (org_id, repo_id)
          REFERENCES repositories(org_id, id) ON DELETE CASCADE,
        CONSTRAINT fk_commit_author FOREIGN KEY (org_id, repo_id, author_id)
          REFERENCES actors(org_id, repo_id, id)
    )""",
    "CREATE INDEX ix_commit_repo_authored ON commits (org_id, repo_id, authored_at)",
    """CREATE TABLE engine_checkpoints (
        id UUID PRIMARY KEY, org_id UUID NOT NULL, job_id UUID NOT NULL,
        engine VARCHAR(40) NOT NULL, cursor VARCHAR(255), processed_count INTEGER NOT NULL,
        engine_version VARCHAR(80) NOT NULL, updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        CONSTRAINT fk_checkpoint_job FOREIGN KEY (org_id, job_id)
          REFERENCES ingestion_jobs(org_id, id) ON DELETE CASCADE,
        CONSTRAINT uq_checkpoint_job_engine UNIQUE (org_id, job_id, engine)
    )""",
    """CREATE TABLE commit_parents (
        org_id UUID NOT NULL, repo_id UUID NOT NULL, child_oid VARCHAR(80) NOT NULL,
        parent_oid VARCHAR(80) NOT NULL, position INTEGER NOT NULL,
        CONSTRAINT pk_commit_parent PRIMARY KEY (org_id, repo_id, child_oid, position),
        CONSTRAINT fk_commit_parent_child FOREIGN KEY (org_id, repo_id, child_oid)
          REFERENCES commits(org_id, repo_id, oid) ON DELETE CASCADE
    )""",
    "CREATE INDEX ix_commit_parent_parent ON commit_parents (org_id, repo_id, parent_oid)",
    """CREATE TABLE d_commit_order (
        org_id UUID NOT NULL, repo_id UUID NOT NULL, commit_oid VARCHAR(80) NOT NULL,
        topological_position INTEGER NOT NULL, chronological_position INTEGER NOT NULL,
        CONSTRAINT pk_d_commit_order PRIMARY KEY (org_id, repo_id, commit_oid),
        CONSTRAINT fk_d_commit_order_commit FOREIGN KEY (org_id, repo_id, commit_oid)
          REFERENCES commits(org_id, repo_id, oid) ON DELETE CASCADE
    )""",
    (
        "CREATE INDEX ix_d_commit_order_topological "
        "ON d_commit_order (org_id, repo_id, topological_position)"
    ),
    """CREATE TABLE file_changes (
        id UUID PRIMARY KEY, org_id UUID NOT NULL, repo_id UUID NOT NULL,
        commit_oid VARCHAR(80) NOT NULL, old_path TEXT, new_path TEXT,
        old_blob_oid VARCHAR(80), new_blob_oid VARCHAR(80), status VARCHAR(1) NOT NULL,
        similarity INTEGER, additions INTEGER NOT NULL, deletions INTEGER NOT NULL,
        CONSTRAINT fk_file_change_commit FOREIGN KEY (org_id, repo_id, commit_oid)
          REFERENCES commits(org_id, repo_id, oid) ON DELETE CASCADE
    )""",
    "CREATE INDEX ix_file_change_repo_path ON file_changes (org_id, repo_id, new_path)",
)

ROLE_DDL = (
    """DO $$ BEGIN
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gittime_api') THEN
        CREATE ROLE gittime_api NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
      END IF;
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gittime_ingest') THEN
        CREATE ROLE gittime_ingest NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
      END IF;
    END $$""",
    "GRANT USAGE ON SCHEMA public TO gittime_api, gittime_ingest",
)

HELPER_DDL = (
    """CREATE FUNCTION app_current_org() RETURNS UUID LANGUAGE sql STABLE AS $$
        SELECT NULLIF(current_setting('app.current_org', true), '')::uuid
    $$""",
    """CREATE FUNCTION app_public_repo_visible(row_org UUID, row_repo UUID)
        RETURNS BOOLEAN LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT EXISTS (
          SELECT 1 FROM repositories r
          WHERE r.org_id = row_org AND r.id = row_repo
            AND r.org_id = '00000000-0000-0000-0000-000000000000'::uuid
            AND r.visibility = 'public' AND r.purge_state = 'active'
        )
    $$""",
)

CORPUS_TABLES = ("actors", "commits", "commit_parents", "refs", "file_changes", "d_commit_order")
PRIVATE_TABLES = ("actor_aliases", "ingestion_jobs", "engine_checkpoints", "purge_tombstones")
ALL_RLS_TABLES = ("organizations", "repositories", *CORPUS_TABLES, *PRIVATE_TABLES)


def upgrade() -> None:
    for statement in ROLE_DDL:
        op.execute(statement)
    for statement in TABLE_DDL:
        op.execute(statement)
    op.execute(
        """INSERT INTO organizations (id, slug, kind)
        VALUES (
          '00000000-0000-0000-0000-000000000000'::uuid,
          'public-corpus',
          'public_corpus'
        )"""
    )
    for statement in HELPER_DDL:
        op.execute(statement)

    for table in ALL_RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    op.execute(
        """CREATE POLICY organizations_read ON organizations FOR SELECT USING (
          id = app_current_org()
          OR id = '00000000-0000-0000-0000-000000000000'::uuid
        )"""
    )
    op.execute(
        """CREATE POLICY repositories_read ON repositories FOR SELECT USING (
          org_id = app_current_org() OR (
            org_id = '00000000-0000-0000-0000-000000000000'::uuid
            AND visibility = 'public' AND purge_state = 'active'
          )
        )"""
    )
    op.execute(
        """CREATE POLICY repositories_api_write ON repositories FOR ALL
        USING (
          pg_has_role(current_user, 'gittime_api', 'member')
          AND org_id = '00000000-0000-0000-0000-000000000000'::uuid
        )
        WITH CHECK (
          pg_has_role(current_user, 'gittime_api', 'member')
          AND org_id = '00000000-0000-0000-0000-000000000000'::uuid
        )"""
    )
    op.execute(
        """CREATE POLICY repositories_ingest_write ON repositories FOR ALL
        USING (pg_has_role(current_user, 'gittime_ingest', 'member'))
        WITH CHECK (pg_has_role(current_user, 'gittime_ingest', 'member'))"""
    )

    for table in CORPUS_TABLES:
        op.execute(
            f"""CREATE POLICY {table}_read ON {table} FOR SELECT USING (
              org_id = app_current_org() OR app_public_repo_visible(org_id, repo_id)
            )"""
        )
        op.execute(
            f"""CREATE POLICY {table}_ingest_write ON {table} FOR ALL
            USING (pg_has_role(current_user, 'gittime_ingest', 'member'))
            WITH CHECK (pg_has_role(current_user, 'gittime_ingest', 'member'))"""
        )

    op.execute(
        """CREATE POLICY ingestion_jobs_api ON ingestion_jobs FOR ALL
        USING (
          pg_has_role(current_user, 'gittime_api', 'member')
          AND app_public_repo_visible(org_id, repo_id)
        )
        WITH CHECK (
          pg_has_role(current_user, 'gittime_api', 'member')
          AND org_id = '00000000-0000-0000-0000-000000000000'::uuid
        )"""
    )
    for table in PRIVATE_TABLES:
        op.execute(
            f"""CREATE POLICY {table}_ingest_write ON {table} FOR ALL
            USING (pg_has_role(current_user, 'gittime_ingest', 'member'))
            WITH CHECK (pg_has_role(current_user, 'gittime_ingest', 'member'))"""
        )

    op.execute("GRANT SELECT ON organizations TO gittime_api, gittime_ingest")
    op.execute("GRANT SELECT, INSERT, UPDATE ON repositories, ingestion_jobs TO gittime_api")
    op.execute(
        "GRANT SELECT ON actors, commits, commit_parents, refs, file_changes, d_commit_order "
        "TO gittime_api"
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO gittime_ingest"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION app_current_org(), app_public_repo_visible(UUID, UUID) "
        "TO gittime_api, gittime_ingest"
    )


def downgrade() -> None:
    for table in reversed(ALL_RLS_TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
    op.execute("DROP FUNCTION IF EXISTS app_public_repo_visible(UUID, UUID)")
    op.execute("DROP FUNCTION IF EXISTS app_current_org()")
