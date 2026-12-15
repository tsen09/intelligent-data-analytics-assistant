"""One lazy pool per database for a single asyncio event loop per worker."""

from asyncio import TaskGroup
from dataclasses import dataclass
from functools import cache

import structlog
from sqlalchemy import URL, Connection, event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ..config import ConfigurationError, get_settings

logger = structlog.get_logger(__name__)


@dataclass(frozen=True, slots=True)
class _Pool:
    engine: AsyncEngine
    sessions: async_sessionmaker[AsyncSession]


def _read_only(connection: Connection) -> None:
    # Reapply on every transaction, including after a caller explicitly commits.
    connection.exec_driver_sql("SET TRANSACTION READ ONLY")


def _create_pool(*, client: bool) -> _Pool:
    settings = get_settings()
    db = settings.client_database if client else settings.database
    target = "client" if client else "internal"
    if db.driver != "postgresql+asyncpg":
        raise ConfigurationError(f"The {target} database requires postgresql+asyncpg")
    if (
        client
        and db.username == settings.database.username
        and (db.host, db.port) == (settings.database.host, settings.database.port)
    ):
        raise ConfigurationError("Use a separate reader login for the client database")

    url = URL.create(
        drivername=db.driver,
        username=db.username,
        password=db.password.get_secret_value(),
        host=db.host,
        port=db.port,
        database=db.name,
    )
    server_settings = {"application_name": f"kathy_{target}"}
    if client:
        server_settings.update(
            default_transaction_read_only="on",
            statement_timeout=f"{settings.text_to_sql.query_timeout_seconds}s",
        )

    engine = create_async_engine(
        url,
        connect_args={"server_settings": server_settings},
        pool_size=db.pool_size,
        max_overflow=db.max_overflow,
        pool_timeout=db.pool_timeout,
        pool_recycle=db.pool_recycle,
        pool_pre_ping=db.pool_pre_ping,
        echo=db.echo,
        hide_parameters=True,
    )
    if client:
        event.listen(engine.sync_engine, "begin", _read_only)
    sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    logger.debug("database.pool_created", target=target)
    return _Pool(engine, sessions)


@cache
def _internal() -> _Pool:
    return _create_pool(client=False)


@cache
def _client() -> _Pool:
    return _create_pool(client=True)


def get_engine() -> AsyncEngine:
    """Return the internal CRUD engine."""
    return _internal().engine


def get_client_engine() -> AsyncEngine:
    """Return the client analytics engine."""
    return _client().engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return _internal().sessions


def get_client_session_factory() -> async_sessionmaker[AsyncSession]:
    return _client().sessions


async def check_databases() -> None:
    """Probe both pools concurrently. Raise on failure or wrong transaction mode."""

    async def probe(engine: AsyncEngine, expected: str) -> None:
        async with engine.connect() as connection:
            await connection.exec_driver_sql("SELECT 1")
            result = await connection.exec_driver_sql("SHOW transaction_read_only")
            if result.scalar_one() != expected:
                raise ConfigurationError("Unexpected database transaction mode")

    async with TaskGroup() as tasks:
        tasks.create_task(probe(get_engine(), "off"))
        tasks.create_task(probe(get_client_engine(), "on"))


async def dispose_engines() -> None:
    """Call after all sessions close, before the worker's event loop exits."""
    async with TaskGroup() as tasks:
        for pool in (_internal, _client):
            if pool.cache_info().currsize:
                engine = pool().engine
                pool.cache_clear()
                tasks.create_task(engine.dispose())
