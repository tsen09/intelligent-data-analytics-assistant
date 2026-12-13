# Kathy configuration

Merge these five files into backend/config. Review existing files before replacing them.
The TOML defines a configuration contract. It requires matching settings models and a model factory in Kathy.

## Local setup

Add the relevant lines to the root .env. Fill in the credentials locally and keep .env out of Git.

```dotenv
ENV=development
KATHY_DATABASE__USERNAME=kathy
KATHY_DATABASE__PASSWORD=
OPENROUTER_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
```

Development needs only OPENROUTER_API_KEY for LLM calls. Staging and production use ANTHROPIC_API_KEY and OPENAI_API_KEY and require KATHY_DATABASE__HOST. Use separate credentials per deployment. Testing uses the kathy_test database and a scripted model. Never point tests at production.

## Loading in kathy.shared.config

1. Read the root .env locally with existing process values taking precedence. Resolve ENV from development, testing, staging or production. Require both TOML files in KATHY_CONFIG_DIR.
2. Recursively merge base.toml and the chosen environment file. Replace scalar and list values. Apply KATHY_ overrides with the double underscore delimiter last. Validate the merged result before caching it.
3. Use typed mappings for llm.providers, llm.profiles and agents. The earlier single llm.model and agent fields become per-profile and per-agent fields. Keep environment derived from ENV. Resolve API keys separately by their exact environment names and keep them out of logs.
4. For every enabled agent, look up its model_profile, then the profile's provider. Reject missing references and empty required credentials. When ENV is testing, require allow_remote=false and reject every provider except mock before creating clients. Register a local scripted test double for mock. Fail startup if it is unavailable.
5. Build clients in the harness. Use the appropriate OpenAI, Anthropic or OpenRouter adapter. Translate output limits to each API and enforce timeouts and tool limits in the runner. Never switch providers implicitly. Check data handling requirements before sending schema or result data to an external service.

## Change one agent

To try Anthropic for the lead locally, edit the existing section in development.toml and supply ANTHROPIC_API_KEY.

```toml
[agents.kathy_lead]
model_profile = "anthropic_sonnet"
```

For a temporary override set KATHY_AGENTS__KATHY_LEAD__MODEL_PROFILE=anthropic_sonnet and restart.
To try a new model, add a new profile and change only the desired agent's reference.
Editing a shared profile affects every agent that uses it.
