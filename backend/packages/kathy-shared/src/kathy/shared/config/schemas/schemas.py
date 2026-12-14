"""Validated configuration sections shared by Kathy applications."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveInt,
    SecretStr,
    StringConstraints,
    field_validator,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Name = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
Port = Annotated[int, Field(ge=1, le=65535)]


class ConfigModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class ApplicationSettings(ConfigModel):
    name: Text
    host: Text
    port: Port
    debug: bool
    reload: bool


class ProviderSettings(ConfigModel):
    api_key_env: str | None = Field(default=None, pattern=r"^[A-Z][A-Z0-9_]*$")
    base_url: Text | None = None


class ModelProfile(ConfigModel):
    provider: Name
    model: Text
    max_output_tokens: PositiveInt


class LLMSettings(ConfigModel):
    allow_remote: bool
    timeout_seconds: PositiveInt
    max_retries: NonNegativeInt
    providers: dict[Name, ProviderSettings]
    profiles: dict[Name, ModelProfile]


class AgentSettings(ConfigModel):
    enabled: bool
    model_profile: Name
    streaming_enabled: bool
    max_tool_calls: NonNegativeInt
    execution_timeout_seconds: PositiveInt


class TextToSQLSettings(ConfigModel):
    read_only: bool
    sql_validation_enabled: bool
    query_timeout_seconds: PositiveInt
    max_result_rows: PositiveInt
    max_correction_attempts: NonNegativeInt
