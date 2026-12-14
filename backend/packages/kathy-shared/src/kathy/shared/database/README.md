# Kathy database access

Install this folder beside `kathy.shared.config` in the editable kathy-shared package. Requires the dual-database settings package, SQLAlchemy 2.x with asyncio, asyncpg and structlog. Set both drivers to `postgresql+asyncpg`. Each worker uses a single asyncio event loop and two independent connection pools. Creating an engine is lazy. The first checkout opens the physical connection.

## PostgreSQL access

Have the database administrator provision separate roles. The following grants are templates for existing tables and newly created roles. Substitute your own database, schema and object names. Provision passwords separately. Apply the appropriate grants as the object owner in each database.

Internal database, connected to kathy_dev

```sql
CREATE ROLE kathy_app LOGIN;
GRANT CONNECT ON DATABASE kathy_dev TO kathy_app;
GRANT USAGE ON SCHEMA app TO kathy_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA app TO kathy_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA app TO kathy_app;
```

Client database, connected to client_analytics

```sql
CREATE ROLE kathy_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT CONNECT ON DATABASE client_analytics TO kathy_reader;
GRANT USAGE ON SCHEMA reporting TO kathy_reader;
GRANT SELECT ON reporting.approved_sales TO kathy_reader;
ALTER ROLE kathy_reader IN DATABASE client_analytics SET default_transaction_read_only = on;
```

Grant SELECT separately on each approved view or table. Check effective privileges inherited through PUBLIC, role memberships, object ownership and executable functions, including SECURITY DEFINER functions. Keep the reader free of write-capable roles and privileges. Review grants after migrations. Use a separate migration role for internal DDL.

The client engine sets the PostgreSQL read-only default and reapplies SET TRANSACTION READ ONLY at each transaction start. The role provides the authorization boundary. The SQL agent must validate generated SQL, restrict allowed objects and enforce result limits. The client statement timeout comes from text_to_sql.query_timeout_seconds. Keep SQL echo disabled for sensitive workloads. SQL text can contain literals even when bind parameters are hidden.

## Configuration

The existing loader reads the internal connection from [database] in TOML plus KATHY_DATABASE__USERNAME and KATHY_DATABASE__PASSWORD. It requires all KATHY_CLIENT_DATABASE__ fields in the environment. The rest of the root settings, including enabled agent credentials, must also validate.

## Application startup

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from kathy.shared.database import check_databases, dispose_engines


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await check_databases()
        yield
    finally:
        await dispose_engines()


app = FastAPI(lifespan=lifespan)
```

Merge the startup and shutdown calls into your existing lifespan if you already have one. The probe checks connectivity and transaction modes. Verify object privileges separately. Dispose after workers finish outstanding requests. After changing settings, restart workers.

## Calling both databases

```python
from sqlalchemy import text
from kathy.shared.database import get_client_db_session, get_db_session


async def record_sales(region: str) -> None:
    async with get_client_db_session() as client:
        total = await client.scalar(
            text(
                "SELECT COALESCE(SUM(amount), 0) FROM reporting.approved_sales WHERE region = :region"
            ),
            {"region": region},
        )
        async with get_db_session() as internal:
            await internal.execute(
                text(
                    "INSERT INTO app.sales_audit (region, total) VALUES (:region, :total)"
                ),
                {"region": region, "total": total},
            )
```

The example assumes your application owns app.sales_audit and the client exposes reporting.approved_sales. The internal scope commits on success and rolls back on exceptions. The client scope closes and rolls back any pending transaction. Each database has its own transaction. Allocate one session per concurrent task. Pass array values as typed SQLAlchemy ARRAY parameters or use PostgreSQL casts with bound lists.

## FastAPI dependencies

```python
from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from kathy.shared.database import get_db, get_client_db

InternalDB = Annotated[AsyncSession, Depends(get_db)]
ClientDB = Annotated[AsyncSession, Depends(get_client_db)]
```

Use these types as route parameters. With get_db, explicitly use async with internal.begin() before your first operation or await internal.commit() before returning a successful response. Both dependency generators close their sessions. Use Base for internal ORM models only. Run migrations only against the internal engine.

## Lower-level API

Use get_engine() and get_client_engine() for SQLAlchemy Core. get_session_factory() and get_client_session_factory() return async_sessionmaker instances. Prefer the context managers for normal work. Use await dispose_engines() in a finally block for standalone scripts and jobs.
