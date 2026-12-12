# Kathy LangChain subagents

Copy the subagent directory to backend/packages/kathy-harness/src/kathy/agents/subagent.
The relative import also works under a plural subagents directory. Adjust imports to match.
Run tests from the extracted archive root with Python 3.13 and the following command.

```bash
uv run --no-project --with langchain==1.6.0 --with pytest python -m pytest -q tests
```

For the Anthropic example, install langchain-anthropic in the harness project.
Set ANTHROPIC_API_KEY and ANTHROPIC_MODEL in the application environment.
Configure logging at application startup. Structured formatters can include agent,
operation, run_id, elapsed_ms, error_type, row_count and truncated when present.

```python
import logging
import os
from contextlib import closing

from langchain_anthropic import ChatAnthropic
from subagent.text_to_sql.agent import TextToSQLAgent

logging.basicConfig(level=logging.INFO)
model = ChatAnthropic(model=os.environ["ANTHROPIC_MODEL"], temperature=0,
                      timeout=30, max_retries=2, max_tokens=1024)
agent = TextToSQLAgent(model=model, db_path="chinook.db",
                       allowed_tables=["Artist", "Album", "Track"])
print(agent.invoke("How many albums are there?"))
with closing(agent.stream("Which five artists have the most albums?")) as tokens:
    for token in tokens:
        print(token, end="", flush=True)
```

Use exact table names from your local database. For example, some Chinook variants
use artists, albums and tracks. Pass reviewed AGENTS.md text via instructions if needed.
There is no automatic skill discovery, persistent memory or filesystem tool.

## Deployment boundaries

- Each call starts fresh. Both wrappers are synchronous. Stream text may include
  pre-tool narration. An exception after partial output means the answer is incomplete.
- Configure one agent per authorized dataset. Only use trusted local SQLite files
  with SQLite 3.37+ and entirely approved tables. Every column and row in those tables
  may reach the model provider. Use a curated extract if narrower access is required.
- The SQLite authorizer, read-only mode, progress handler and output caps are defense
  in depth. The progress handler is cooperative. Enforce hard resource limits, concurrency,
  authentication and request deadlines in the hosting service.
- These modules do not log prompts, SQL or rows. Separately review callbacks, tracing,
  model-provider data handling and upstream exception logging before deployment.
- The model can select tools and interpret results incorrectly. Reconcile important
  metrics independently. This example executes permitted SQL locally. For a separate
  Kathy approval workflow replace run_query with a governed execution service.
- Additional specialists inherit BaseSubAgent, define a stable name and pass their
  model, prompt, tools and optional middleware to super().__init__.
