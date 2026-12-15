"""Kathy's validated settings and process-local cache."""

from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any, Self

from pydantic import PrivateAttr, SecretStr, ValidationError, model_validator

from .enums import Environment
from .loader import ConfigurationError, read_sources
from kathy.shared.config.schemas import (
    AgentSettings,
    ApplicationSettings,
    ConfigModel,
    DatabaseSettings,
    ClientDatabaseSettings,
    LLMSettings,
    LoggingSettings,
    ModelProfile,
    Name,
    TextToSQLSettings,
)


class Settings(ConfigModel):
    """Use load_settings for an independent snapshot or get_settings for shared access."""

    environment: Environment
    application: ApplicationSettings
    database: DatabaseSettings
    client_database: ClientDatabaseSettings
    logging: LoggingSettings
    llm: LLMSettings
    agents: dict[Name, AgentSettings]
    text_to_sql: TextToSQLSettings
    _api_keys: dict[str, SecretStr] = PrivateAttr(default_factory=dict)

    @model_validator(mode="after")
    def validate_routes(self) -> Self:
        if self.environment == Environment.TESTING and self.llm.allow_remote:
            raise ConfigurationError("Testing requires llm.allow_remote=false")
        for name, profile in self.llm.profiles.items():
            if profile.provider not in self.llm.providers:
                raise ConfigurationError(f"Unknown provider for llm.profiles.{name}")
        for name, agent in self.agents.items():
            profile = self.llm.profiles.get(agent.model_profile)
            if profile is None:
                raise ConfigurationError(f"Unknown model_profile for agents.{name}")
            if (
                agent.enabled
                and not self.llm.allow_remote
                and profile.provider != "mock"
            ):
                raise ConfigurationError(
                    f"Only mock models are allowed for agents.{name} when remote calls are disabled"
                )
        return self

    def model_for(self, agent_name: str) -> ModelProfile:
        """Resolve an enabled agent's model without exposing its secret."""
        agent = self.agents.get(agent_name)
        if agent is None or not agent.enabled:
            raise ConfigurationError(f"Unknown or disabled agent {agent_name}")
        return self.llm.profiles[agent.model_profile]

    def api_key_for(self, agent_name: str) -> SecretStr | None:
        """Return the active provider credential. Mock agents have no key."""
        provider = self.model_for(agent_name).provider
        if provider == "mock":
            return None
        if provider not in self._api_keys:
            raise ConfigurationError(f"No credential loaded for {provider}")
        return self._api_keys[provider]


def load_settings(
    *,
    config_dir: str | Path | None = None,
    env_file: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
    overrides: Mapping[str, Any] | None = None,
) -> Settings:
    """Load once without caching. An explicit environ replaces os.environ."""
    data, variables = read_sources(
        config_dir=config_dir, env_file=env_file, environ=environ, overrides=overrides
    )
    try:
        settings = Settings.model_validate(data)
    except ValidationError as exc:
        # Never include the raw input mapping or a credential in startup output.
        errors = []
        for error in exc.errors(include_input=False, include_url=False):
            path = ".".join(map(str, error["loc"])) or "settings"
            errors.append(f"{path} — {error['msg']}")
        raise ConfigurationError(
            "Invalid Kathy configuration\n" + "\n".join(errors)
        ) from None

    for name, agent in settings.agents.items():
        if not agent.enabled:
            continue
        provider = settings.model_for(name).provider
        if provider == "mock":
            continue
        key_name = settings.llm.providers[provider].api_key_env
        if not key_name:
            raise ConfigurationError(f"Set llm.providers.{provider}.api_key_env")
        key = variables.get(key_name, "").strip()
        if not key:
            raise ConfigurationError(f"Missing {key_name} required by {name}")
        settings._api_keys[provider] = SecretStr(key)
    return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cache a validated snapshot per process. Reset with get_settings.cache_clear()."""
    return load_settings()
