from __future__ import annotations

import asyncio
from uuid import uuid4

import asyncpg

from gittime_core.constants import PUBLIC_ORG_ID
from gittime_core.settings import get_settings

RLS_TABLES = {
    "organizations",
    "repositories",
    "actors",
    "actor_aliases",
    "commits",
    "commit_parents",
    "refs",
    "file_changes",
    "ingestion_jobs",
    "engine_checkpoints",
    "d_commit_order",
    "purge_tombstones",
}


def asyncpg_url() -> str:
    return get_settings().migration_database_url.replace("postgresql+asyncpg://", "postgresql://")


async def expect_denied(connection: asyncpg.Connection, statement: str, *args: object) -> None:
    savepoint = connection.transaction()
    await savepoint.start()
    try:
        await connection.execute(statement, *args)
    except (asyncpg.InsufficientPrivilegeError, asyncpg.ForeignKeyViolationError):
        await savepoint.rollback()
        return
    await savepoint.rollback()
    raise AssertionError(f"statement unexpectedly succeeded: {statement}")


async def validate() -> None:
    connection = await asyncpg.connect(asyncpg_url())
    transaction = connection.transaction()
    await transaction.start()
    try:
        rows = await connection.fetch(
            """SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relname = ANY($1::text[])""",
            sorted(RLS_TABLES),
        )
        observed = {row["relname"] for row in rows}
        if observed != RLS_TABLES:
            raise AssertionError(f"missing RLS tables: {sorted(RLS_TABLES - observed)}")
        if any(not row["relrowsecurity"] or not row["relforcerowsecurity"] for row in rows):
            raise AssertionError("every application table must enable and force RLS")

        tenant_org = uuid4()
        public_repo = uuid4()
        private_repo = uuid4()
        await connection.execute(
            "INSERT INTO organizations (id, slug, kind) VALUES ($1, $2, 'tenant')",
            tenant_org,
            f"smoke-{tenant_org}",
        )
        await connection.execute(
            """INSERT INTO repositories (
              id, org_id, provider, provider_repository_id, owner, name, clone_url,
              default_branch, visibility, purge_state
            ) VALUES ($1, $2, 'github', $3, 'gittime', 'public-smoke',
              'https://github.com/gittime/public-smoke.git', 'main', 'public', 'active')""",
            public_repo,
            PUBLIC_ORG_ID,
            9_000_000_001,
        )
        await connection.execute(
            """INSERT INTO repositories (
              id, org_id, provider, provider_repository_id, owner, name, clone_url,
              default_branch, visibility, purge_state
            ) VALUES ($1, $2, 'github', $3, 'tenant', 'private-smoke',
              'https://github.com/tenant/private-smoke.git', 'main', 'private', 'active')""",
            private_repo,
            tenant_org,
            9_000_000_002,
        )

        await connection.execute("SET LOCAL ROLE gittime_api")
        public_count = await connection.fetchval(
            "SELECT count(*) FROM repositories WHERE id = $1", public_repo
        )
        private_count = await connection.fetchval(
            "SELECT count(*) FROM repositories WHERE id = $1", private_repo
        )
        if public_count != 1 or private_count != 0:
            raise AssertionError("API role public/private visibility policy is incorrect")
        await expect_denied(connection, "SELECT count(*) FROM actor_aliases")
        await expect_denied(
            connection,
            """INSERT INTO commits (
              org_id, repo_id, oid, tree_oid, author_name, committer_name,
              authored_at, committed_at, subject, body, is_merge, is_revert, reachable
            ) VALUES ($1, $2, 'a', 'b', 'A', 'A', now(), now(), 'x', '', false, false, true)""",
            PUBLIC_ORG_ID,
            public_repo,
        )

        await connection.execute("RESET ROLE")
        await connection.execute("SET LOCAL ROLE gittime_ingest")
        await expect_denied(
            connection,
            """INSERT INTO actors (org_id, repo_id, id, display_name)
            VALUES ($1, $2, $3, 'cross-tenant')""",
            PUBLIC_ORG_ID,
            private_repo,
            uuid4(),
        )
    finally:
        await transaction.rollback()
        await connection.close()


if __name__ == "__main__":
    asyncio.run(validate())
    print("security-smoke: RLS, role grants, and tenant-safe foreign keys are enforced")
