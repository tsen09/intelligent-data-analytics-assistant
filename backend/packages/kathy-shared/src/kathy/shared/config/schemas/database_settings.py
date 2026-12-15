from typing import Annotated

from pydantic import (
    Field,
    NonNegativeInt,
    PositiveInt,
    SecretStr,
    field_validator,
)

from .schemas import ConfigModel
from .schemas import Text, Port

Driver = Annotated[
    Text,
    Field(
        pattern=r"^[A-Za-z][A-Za-z0-9_]*(?:[+][A-Za-z0-9_]+)?$"
    ),
]


class _DatabaseConnection(ConfigModel):
    """Shared connection fields and validation for both databases."""

    # ------------------------------------------------------------------------
    # Connection Configuration
    # ------------------------------------------------------------------------

    driver: Driver
    host: Text
    port: Port
    name: Text

    # ------------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------------

    username: Text = Field(
        exclude=True,
        repr=False,
    )

    password: SecretStr = Field(
        exclude=True,
        repr=False,
    )

    # ------------------------------------------------------------------------
    # Connection Pool Configuration
    # ------------------------------------------------------------------------

    pool_size: PositiveInt
    max_overflow: NonNegativeInt
    pool_timeout: PositiveInt
    pool_recycle: PositiveInt
    pool_pre_ping: bool

    # ------------------------------------------------------------------------
    # SQLAlchemy Configuration
    # ------------------------------------------------------------------------

    echo: bool

    # ------------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------------

    @field_validator("password")
    @classmethod
    def require_password(cls, value: SecretStr) -> SecretStr:
        """Reject empty or whitespace-only database passwords."""

        if not value.get_secret_value().strip():
            raise ValueError("Database password is empty")

        return value


class DatabaseSettings(_DatabaseConnection):
    """Kathy's internal application database configuration."""

    # ------------------------------------------------------------------------
    # Connection Configuration
    # ------------------------------------------------------------------------

    driver: Driver = "postgresql+asyncpg"
    host: Text = "localhost"
    port: Port = 5432
    name: Text = "kathy_dev"

    # ------------------------------------------------------------------------
    # Connection Pool Configuration
    # ------------------------------------------------------------------------

    pool_size: PositiveInt = 5
    max_overflow: NonNegativeInt = 5
    pool_timeout: PositiveInt = 30
    pool_recycle: PositiveInt = 1800
    pool_pre_ping: bool = True

    # ------------------------------------------------------------------------
    # SQLAlchemy Configuration
    # ------------------------------------------------------------------------

    echo: bool = False


class ClientDatabaseSettings(_DatabaseConnection):
    """
    Client-provided analytics database configuration.

    All connection parameters and credentials must be explicitly
    supplied through environment variables.

    The client database is independent of Kathy's internal database.
    """