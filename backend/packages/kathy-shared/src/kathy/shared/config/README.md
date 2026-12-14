# Kathy configuration

`kathy.shared.config` gives Kathy's applications and agents a validated view of the selected environment. Use `get_settings()` in application code and `load_settings()` when you need an independent snapshot.

**Where to make changes**

| I want to… | Where to start |
|---|---|
| Run Kathy locally | [Quick start](#quick-start) |
| Change a default for every environment | [base.toml](../../../../../../config/base.toml) |
| Change one deployment | [Environment files](#environment-files) |
| Switch the model for one agent | [Configure agents and models](#configure-agents-and-models) |
| Use a setting in Python | [Python API](#python-api) |
| Diagnose a startup failure | [Troubleshooting](#troubleshooting) |

## Quick start

Run the shell commands below from the repository root. The setup script prepares Python 3.13 and installs the local packages, including `kathy-shared`, into `backend/.venv`.

```bash
bash kathy.sh setup
```

Create or edit the repository's root `.env`. Keep existing values you need. Replace both placeholders with real credentials for development and keep this file out of Git.

```dotenv
ENV=development
KATHY_DATABASE__USERNAME=kathy
KATHY_DATABASE__PASSWORD="replace-with-local-database-password"
OPENROUTER_API_KEY="replace-with-openrouter-key"
```

The supplied development configuration selects PostgreSQL at `localhost:5432` with database `kathy_dev`. Both enabled agents use OpenRouter. If your database is elsewhere, set `KATHY_DATABASE__HOST` and `KATHY_DATABASE__PORT`.

### Check the configuration before starting the server

```bash
backend/.venv/bin/python - <<'PY'
from kathy.shared.config import get_settings

settings = get_settings()
print(settings.environment.value, settings.application.port)
for name, agent in settings.agents.items():
    if agent.enabled:
        profile = settings.model_for(name)
        print(name, profile.provider, profile.model)
PY
```

With the supplied development files and no other overrides, expect this output.

```text
development 8000
kathy_lead openrouter openai/gpt-5-mini
text_to_sql_agent openrouter openai/gpt-5-mini
```

This check validates settings and the presence of required credentials. It makes no database or model requests. Start the application separately.

```bash
./kathy.sh run
```

## Environment files

Kathy always reads [base.toml](../../../../../../config/base.toml) and exactly one environment file. Both must exist. Set `ENV` explicitly using one of the lowercase names below.

| ENV | File | Default database | Lead / Text-to-SQL profiles | Required provider keys |
|---|---|---|---|---|
| `development` | [development.toml](../../../../../../config/development.toml) | `kathy_dev` | `router_mini` / `router_mini` | `OPENROUTER_API_KEY` |
| `testing` | [testing.toml](../../../../../../config/testing.toml) | `kathy_test` | `fixture` / `fixture` | None |
| `staging` | [staging.toml](../../../../../../config/staging.toml) | `kathy_staging` | `anthropic_sonnet` / `openai_mini` | `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` |
| `production` | [production.toml](../../../../../../config/production.toml) | `kathy_prod` | `anthropic_sonnet` / `openai_mini` | `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` |

Every environment requires a database username and nonblank password. Staging and production also require `KATHY_DATABASE__HOST`. Supply these through the deployment environment or its secret manager. The default `.env` can be absent when the process supplies everything.

**Keep test data isolated.** Selecting `ENV=testing` still applies database overrides from the process and `.env`. Check the resolved host and database name before running tests that write data.

## Configuration loading lifecycle

Importing the package performs no configuration I/O. The first call to `get_settings()` loads and validates the configuration. Subsequent calls in that process reuse it.

```mermaid
flowchart TD
    A["get_settings()"] --> B{"Cached snapshot?"}
    B -->|Yes| Z["Return Settings"]
    B -->|No| C["load_settings()"]
    D["Direct load_settings() call"] --> C
    C --> E["Resolve paths and read .env"]
    E --> F["Overlay process variables and select ENV"]
    F --> G["Merge base.toml and ENV.toml"]
    G --> H["Apply nested variables, then Python overrides"]
    H --> I["Validate fields and model references"]
    I --> J["Resolve credentials for enabled agents"]
    J --> K{"Called via get_settings()?"}
    K -->|Yes| L["Cache snapshot in this process"]
    L --> Z
    K -->|No| Z
```

A failed load raises `ConfigurationError` and leaves no new cached snapshot. The launcher also checks `ENV` and file paths before calling the package. Uvicorn workers build their own snapshots.

### Precedence and merging

Higher rows win when two sources set the same field.

| Priority | Source | Example |
|---|---|---|
| 1 | Explicit `load_settings(overrides=...)` | `{"application": {"port": 9100}}` |
| 2 | Process environment | `KATHY_APPLICATION__PORT=9000` |
| 3 | Root `.env` | `KATHY_APPLICATION__PORT=8500` |
| 4 | Selected TOML | `[application]` in `development.toml` |
| 5 | Shared TOML | `[application]` in `base.toml` |

Tables merge recursively. A development override of `application.port` preserves the inherited host, name and other fields. Scalars and lists replace earlier values. Select the environment with `ENV` before the merge. Python field overrides cannot change which file was read.

Use uppercase `KATHY_` followed by the field path, with **two underscores** between levels. Pydantic converts values such as `9000` and `false` to the declared types.

```bash
KATHY_APPLICATION__PORT=9000 KATHY_APPLICATION__RELOAD=false ./kathy.sh run
KATHY_LOGGING__LEVEL=DEBUG ./kathy.sh run
KATHY_TEXT_TO_SQL__MAX_RESULT_ROWS=50 ./kathy.sh run
```

### File discovery and the launcher

- `run.sh` defaults `KATHY_CONFIG_DIR` to `backend/config` and `KATHY_ENV_FILE` to the root `.env`. Set custom paths in the shell **before** launching. Paths are chosen before reading `.env`.
- Direct Python calls from the repository root or `backend/` find the standard layout automatically. From a notebook or another directory, pass explicit paths or export the two path variables.
- The Python loader reads dotenv values without changing `os.environ`. The launcher also loads them into its process for child applications. Existing process values win, even when empty. Dotenv interpolation is disabled, so use literal values.
- `KATHY_APP_MODULE` selects the Uvicorn entry point in `run.sh`. It is separate from the application settings model.

## Configure agents and models

An agent selects a **profile**. The profile specifies the model identifier, token limit and **provider**. The provider tells Kathy which environment variable holds the API key.

### Switch one agent

For a single development run, supply `ANTHROPIC_API_KEY` alongside the existing OpenRouter key, then run the following command.

```bash
KATHY_AGENTS__TEXT_TO_SQL_AGENT__MODEL_PROFILE=anthropic_sonnet ./kathy.sh run
```

For a persistent change, edit the existing section in `development.toml`. TOML rejects duplicate table headers.

```toml
[agents.text_to_sql_agent]
model_profile = "anthropic_sonnet"
```

The lead keeps using OpenRouter. Only Text-to-SQL moves to Anthropic. Repeat the quick-start check to verify both assignments.

### Add a profile without changing other agents

Add this new table to `base.toml` for reuse across environments, or to one environment file for a local experiment.

```toml
[llm.profiles.sql_mini]
provider = "openai"
model = "gpt-5-mini"
max_output_tokens = 4096
```

Set the existing agent's `model_profile` to `"sql_mini"` and provide `OPENAI_API_KEY`. Editing a shared profile affects every agent referencing it. A provider-specific model ID can contain punctuation even though profile names use lowercase identifiers.

### Register a provider or agent

The following templates show the supported fields. Replace the example endpoint and model ID with values supported by your adapter before enabling the agent.

```toml
[llm.providers.example]
api_key_env = "EXAMPLE_API_KEY"
base_url = "https://example.invalid/v1"

[llm.profiles.example_summary]
provider = "example"
model = "example-model"
max_output_tokens = 2048

[agents.summary_agent]
enabled = false
model_profile = "example_summary"
streaming_enabled = false
max_tool_calls = 0
execution_timeout_seconds = 60
```

- Provider, profile and agent names must match `^[a-z][a-z0-9_]*$`. Use single underscores within names to keep environment overrides unambiguous.
- Every profile must reference an existing provider. Every agent, including a disabled one, must reference an existing profile.
- Enabled non-mock agents require a nonblank key in the variable named by `api_key_env`. Keep the actual value outside TOML. A provider's `base_url` is optional.
- In testing, `llm.allow_remote` must be false. Whenever remote access is disabled, every enabled agent must use provider `mock`. Assign new enabled agents to `fixture` in `testing.toml`.
- The harness must implement the provider adapter, agent and mock behavior. Configuration alone does not create clients, enforce network isolation or execute tools.

## Python API

Use the package's public imports. Prefer passing the relevant section into a component when it only needs a few settings.

```python
from kathy.shared.config import Environment, Settings, get_settings

def describe_runtime(settings: Settings) -> str:
    app = settings.application
    return f"{app.name} ({settings.environment.value}) on {app.host}:{app.port}"

settings = get_settings()
print(describe_runtime(settings))
print(settings.logging.level.value)
print(settings.database.pool_size)
print(settings.text_to_sql.max_result_rows)

if settings.environment == Environment.TESTING:
    assert not settings.llm.allow_remote
```

### Resolve an agent for the harness

```python
from kathy.shared.config import get_settings

settings = get_settings()
name = "text_to_sql_agent"
agent = settings.agents[name]
profile = settings.model_for(name)
provider = settings.llm.providers[profile.provider]
key = settings.api_key_for(name)

print(profile.provider, profile.model, profile.max_output_tokens)
print(agent.streaming_enabled, agent.max_tool_calls)
print(settings.llm.timeout_seconds, settings.llm.max_retries)
```

`model_for()` and `api_key_for()` raise `ConfigurationError` for unknown or disabled agents. Direct dictionary access raises `KeyError` for a missing name. The API key is a Pydantic `SecretStr` or `None` for a mock. The database password is also a `SecretStr`. Call `.get_secret_value()` only where the client needs the raw credential. Never print it. The database password and private API keys are excluded from `model_dump()`.

### Independent snapshots and tests

`load_settings()` accepts four optional keyword arguments. It always validates a fresh snapshot and leaves the shared cache alone.

| Argument | Purpose |
|---|---|
| `config_dir` | Directory containing both TOML files |
| `env_file` | Explicit path to an existing dotenv file |
| `environ` | Replacement for the process environment mapping. Dotenv values still load. |
| `overrides` | Nested Python dictionary applied after environment overrides |

For an isolated test, use an empty dotenv file as well as an explicit environment. This example runs from the repository root and needs no live services.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from kathy.shared.config import load_settings

with TemporaryDirectory() as directory:
    empty_env = Path(directory) / ".env"
    empty_env.touch()
    settings = load_settings(
        config_dir=Path("backend/config"),
        env_file=empty_env,
        environ={
            "ENV": "testing",
            "KATHY_DATABASE__USERNAME": "test_user",
            "KATHY_DATABASE__PASSWORD": "dummy-test-value",
        },
        overrides={"application": {"port": 9100}},
    )
    assert settings.application.port == 9100
    assert settings.model_for("kathy_lead").provider == "mock"
    assert settings.api_key_for("kathy_lead") is None
```

### Cache and updates

Restart running processes after editing configuration or rotating credentials. For tests that patch the environment, call `get_settings.cache_clear()` before loading and again during cleanup. Clearing the cache affects future calls in the current process. Existing references still point to the previous snapshot.

Pydantic freezes model attributes, but nested dictionaries remain mutable. Treat the entire snapshot as read-only. Use `load_settings(overrides=...)` for variations.

## Settings reference

The Python attribute names mirror TOML sections. The supplied files provide the defaults. Unknown fields fail validation.

| Section | Fields and constraints |
|---|---|
| `application` | `name`, `host`, `port` (1–65535), `debug`, `reload` |
| `database` | `driver`, `host`, `port`, `name`, `username`, `password`, `pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`, `pool_pre_ping`, `echo`. Supply the password outside TOML. |
| `logging` | `level` (DEBUG, INFO, WARNING, ERROR, CRITICAL), `format` (development or json), `console_enabled`, `file_enabled`, `directory`, `rotation`, `retention_days`, `compression` |
| Logging privacy | `redact_sensitive_data`, `log_prompts`, `log_completions`, `log_query_results` belong under `[logging]`. Review data sensitivity before enabling content logs. |
| `llm` | `allow_remote`, `timeout_seconds`, `max_retries`, `providers`, `profiles` |
| `llm.providers.<name>` | `api_key_env`, `base_url` |
| `llm.profiles.<name>` | `provider`, `model`, `max_output_tokens` |
| `agents.<name>` | `enabled`, `model_profile`, `streaming_enabled`, `max_tool_calls`, `execution_timeout_seconds` |
| `text_to_sql` | `read_only`, `sql_validation_enabled`, `query_timeout_seconds`, `max_result_rows`, `max_correction_attempts` |

Timeouts, token limits, row limits and pool size must be positive. Retry counts, tool calls, correction attempts and pool overflow may be zero. Apply SQL limits in the executor and use read-only credentials for analytics sources. The internal `database` section configures Kathy's own database.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Missing or invalid ENV | Use `testing` rather than `test`. Check the shell value before editing `.env`. |
| Missing or invalid TOML | Check `KATHY_CONFIG_DIR`, both file names and duplicate tables. Set an absolute directory when running outside the repository. |
| Missing database fields | Set username and password in every environment. Supply host in staging and production. |
| Missing provider credential | Check the enabled agent's final profile, the provider's `api_key_env` and any empty shell variable masking a dotenv value. |
| Unknown profile or provider | Check references in every table, including disabled agents and inherited profiles. |
| Remote calls disabled | Use the `fixture` profile for enabled test agents and keep `allow_remote = false`. |
| Extra inputs are not permitted | Check TOML spelling and nested `KATHY_` variable paths against the settings reference. |
| Changes appear ignored | Check higher-priority overrides, restart workers and verify the selected profile again. |

Catch `ConfigurationError` at a CLI or application boundary if you want a concise startup message. Stop startup when validation fails.

```python
from kathy.shared.config import ConfigurationError, get_settings

try:
    settings = get_settings()
except ConfigurationError as error:
    raise SystemExit(str(error)) from None
```

For implementation details, see [public exports](__init__.py), [enums](enums.py), [section schemas](schemas/schemas.py), [source loading](loader.py) and [settings validation and caching](settings.py).
