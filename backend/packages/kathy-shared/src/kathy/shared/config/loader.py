"""Resolve Kathy's configuration without modifying the process environment."""

import os
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

from .enums import Environment


class ConfigurationError(ValueError):
    """A configuration source or setting is invalid."""


def _merge(target: dict[str, Any], source: Mapping[str, Any]) -> None:
    for key, value in source.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _merge(target[key], value)
        else:
            target[key] = value


def _read(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as stream:
            data = tomllib.load(stream)
    except (OSError, ValueError):
        raise ConfigurationError(
            f"Missing, unreadable or invalid TOML file at {path}"
        ) from None
    if {"environment", "api_keys"} & data.keys():
        raise ConfigurationError(f"Reserved configuration field in {path.name}")
    if isinstance(data.get("database"), dict) and "password" in data["database"]:
        raise ConfigurationError("Supply KATHY_DATABASE__PASSWORD outside TOML")
    return data


def _apply_variables(data: dict[str, Any], variables: Mapping[str, str]) -> None:
    # Ignore standalone launcher options such as KATHY_APP_MODULE.
    for key, value in variables.items():
        if not key.startswith("KATHY_") or "__" not in key:
            continue
        parts = key.removeprefix("KATHY_").lower().split("__")
        if not all(parts) or parts[0] in {"environment", "api_keys"}:
            raise ConfigurationError("Invalid nested Kathy environment variable")
        section = data
        for part in parts[:-1]:
            child = section.setdefault(part, {})
            if not isinstance(child, dict):
                raise ConfigurationError(f"Invalid configuration path {key}")
            section = child
        section[parts[-1]] = value


def read_sources(
    *,
    config_dir: str | Path | None = None,
    env_file: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
    overrides: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Explicit arguments, process, dotenv, environment TOML, base TOML (highest first)."""
    process = dict(os.environ if environ is None else environ)
    location = config_dir or process.get("KATHY_CONFIG_DIR")
    if location:
        directory = Path(location).resolve()
    else:
        cwd = Path.cwd()
        directory = cwd / "config" if cwd.name == "backend" else cwd / "backend/config"

    default_file = (
        directory.parent.parent / ".env"
        if directory.parent.name == "backend"
        else Path.cwd() / ".env"
    )
    path = Path(env_file or process.get("KATHY_ENV_FILE") or default_file)
    variables: dict[str, str] = {}
    if path.is_file():
        try:
            variables = {
                k: v
                for k, v in dotenv_values(path, interpolate=False).items()
                if v is not None
            }
        except (OSError, UnicodeError):
            raise ConfigurationError(f"Cannot read {path}") from None
    elif env_file is not None or (
        process.get("KATHY_ENV_FILE")
        and path != default_file
        and path != Path.cwd().parent / ".env"
    ):
        raise ConfigurationError(f"Missing environment file at {path}")
    variables.update(process)
    try:
        stage = Environment(variables.get("ENV"))
    except ValueError:
        raise ConfigurationError(
            "Set ENV to development, testing, staging or production"
        ) from None

    data = _read(directory / "base.toml")
    _merge(data, _read(directory / f"{stage.value}.toml"))
    _apply_variables(data, variables)
    if overrides:
        _merge(data, overrides)
    data["environment"] = stage
    return data, variables
