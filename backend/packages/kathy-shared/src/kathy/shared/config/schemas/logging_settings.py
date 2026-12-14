from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, StringConstraints, field_validator, model_validator

from .schemas import ConfigModel
from ..enums import LogLevel

# ConfigModel is already defined above this class in schemas.py.

ConsoleFormat = Literal["auto", "console", "json"]
RotationWhen = Literal[
    "S", "M", "H", "D", "midnight",
    "W0", "W1", "W2", "W3", "W4", "W5", "W6",
]
LoggerNamespace = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]


class LoggingSettings(ConfigModel):
    """Configure logging outputs, rotation, and data redaction."""

    level: LogLevel = LogLevel.INFO
    format: ConsoleFormat = "auto"
    console_enabled: bool = True
    file_enabled: bool = True
    directory: Path = Path("logs")
    module_namespace: LoggerNamespace = "kathy"

    rotation: RotationWhen = "midnight"
    rotation_interval: int = Field(default=1, ge=1)
    retention_days: int = Field(default=14, ge=0)
    compression: bool = True

    redact_sensitive_data: bool = True
    log_prompts: bool = False
    log_completions: bool = False
    log_query_results: bool = False

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("format", mode="before")
    @classmethod
    def normalize_format(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip().lower()
            return "console" if value == "development" else value
        return value

    @field_validator("directory", mode="before")
    @classmethod
    def validate_directory(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("Logging directory cannot be empty")
        return value

    @field_validator("rotation", mode="before")
    @classmethod
    def normalize_rotation(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip().upper()
            return "midnight" if value == "MIDNIGHT" else value
        return value

    @model_validator(mode="after")
    def validate_outputs(self) -> Self:
        if not (self.console_enabled or self.file_enabled):
            raise ValueError("At least one logging output must be enabled")
        return self