from collections.abc import AsyncIterator
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from gittime_core.settings import get_settings

settings = get_settings()
api_engine = create_async_engine(settings.database_url, pool_pre_ping=True)
ingest_engine = create_async_engine(settings.ingest_database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(api_engine, expire_on_commit=False)
IngestSessionFactory = async_sessionmaker(ingest_engine, expire_on_commit=False)


async def set_request_context(
    session: AsyncSession,
    *,
    org_id: UUID | None,
    is_anonymous: bool,
) -> None:
    """Set transaction-local RLS context; values cannot leak through the pool."""
    await session.execute(
        text("SELECT set_config('app.current_org', :org_id, true)"),
        {"org_id": str(org_id) if org_id else ""},
    )
    await session.execute(
        text("SELECT set_config('app.is_anonymous', :value, true)"),
        {"value": str(is_anonymous).lower()},
    )


async def anonymous_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session, session.begin():
        await set_request_context(session, org_id=None, is_anonymous=True)
        yield session
