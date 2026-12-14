"""Async transaction scopes and FastAPI yield dependencies."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

from .engines import get_client_session_factory, get_session_factory


class Base(DeclarativeBase):
    """Declarative metadata for Kathy's internal tables only."""


@asynccontextmanager
async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Commit on success, roll back on error and always close the session."""
    factory = get_session_factory()
    async with factory.begin() as session:
        yield session


@asynccontextmanager
async def get_client_db_session() -> AsyncIterator[AsyncSession]:
    """Close the reader session and roll back any open transaction on exit."""
    factory = get_client_session_factory()
    async with factory() as session:
        yield session


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI internal dependency. Commit explicitly before returning a response."""
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def get_client_db() -> AsyncIterator[AsyncSession]:
    """FastAPI read-only client dependency."""
    async with get_client_db_session() as session:
        yield session
