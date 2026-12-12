# Kathy Harness

The agent orchestration and execution package for **Kathy, the Enterprise Business Intelligence Agent**.

`kathy-harness` coordinates the work behind a business question, from selecting an approved metric to producing a report that a reviewer can trace back to its sources. Kathy leads the assignment. Eight specialist subagents handle data discovery, analysis, document processing, reporting, and monitoring.

> **Under development** — This README describes the target architecture. The package layout, imports, and commands are illustrative until implemented and tested.

## Features

- **Conversational analysis** — Clarify the business question, audience, reporting period, and comparison basis. Carry those choices into follow-up requests.
- **Background execution** — Run assignments independently of the chat session, save progress, and resume after clarification or interruption.
- **Governed data access** — Apply the requester's permissions to source discovery, document retrieval, query execution, and report access.
- **Reproducible analysis** — Record metric versions, filters, source dates, calculations, and reconciliation checks alongside each result.
- **Evidence and reporting** — Combine numerical findings with cited business commentary. Generate briefs, charts, technical appendices, and correspondence drafts.
- **Recurring intelligence** — Run scheduled reviews and investigate configured thresholds or anomalies.
- **Operational controls** — Bound retries, tool calls, execution time, and model usage. Track latency and cost per completed report.

---

## Architecture

A chat request, schedule, or monitoring event starts an assignment. Kathy chooses the smallest set of specialists needed. The runtime manages each task's execution and returns its results to Kathy for review.

```mermaid
flowchart TD
    A["Chat, schedule, or monitoring event"] --> B["Kathy · Lead agent"]
    B --> C{"Is the scope clear?"}
    C -->|No| D["Request clarification and save progress"]
    D -->|User replies| B
    C -->|Yes| E["Run selected tasks with access checks"]
    E --> F["Database understanding, Text-to-SQL, Analytics"]
    E --> G["Document ingestion and Evidence retrieval"]
    E --> H["Monitoring"]
    F --> I["Kathy reconciles findings and flags gaps"]
    G --> I
    H --> I
    I --> J["Direct answer or alert"]
    I --> K["Report generation or Correspondence"]
    K --> L["Brief or draft for review"]
```

A policy lookup can go directly to evidence retrieval. A quarterly portfolio review can run database analysis and document retrieval in parallel once the reporting scope is agreed.

### Lead agent

**Kathy** (`KathyLeadAgent`) owns the assignment from the first question through the final response.

1. Establish the business objective, audience, entities, period, and expected output.
2. Resolve ambiguous terms against approved company definitions or ask the user for clarification.
3. Break the assignment into tasks, identify dependencies, and select specialists and permitted tools.
4. Reconcile results across sources. Surface conflicting definitions, stale data, and missing evidence.
5. Return an answer or commission a report. Link follow-up revisions to the original assignment.

### Specialist subagents

| Subagent | Responsibility | Primary output | Phase |
| --- | --- | --- | --- |
| Database understanding | Identify what each row represents, valid keys and joins, lineage, and data freshness. | Versioned schema map and join paths | 1 |
| Text-to-SQL | Translate approved metrics, filters, and joins into a query for the target database dialect. | Query plan and candidate SQL | 1 |
| Analytics | Calculate trends, segment contributions, and variances against a prior period or plan. Check that breakdowns reconcile to totals. | Reconciled tables, calculations, and assumptions | 1 |
| Report generation | Present verified findings at the level of detail appropriate for the audience. | Executive brief, charts, or technical appendix | 1 |
| Document ingestion | Parse approved documents, apply OCR to scanned pages, and preserve versions, page locations, and permissions. | Searchable records with source metadata | 2 |
| Evidence retrieval | Locate relevant passages in accessible reports, policies, project records, and commentary. | Dated citations with source locations | 2 |
| Correspondence | Draft memos, directives, and briefing notes from verified findings and approved templates. Flag missing owners or deadlines. | Draft for human review | 2 |
| Monitoring | Check freshness and evaluate configured thresholds or anomaly rules. | Exception with observed value, baseline, and evidence | 3 |

The Text-to-SQL subagent proposes a query. The runtime validates it and invokes a read-only execution tool under the requester's access scope. Correspondence remains a draft until a human reviews it.

---

## Directory Structure

The proposed package lives under `backend/packages/kathy-harness/`. The layout shows the main modules and omits routine Python package files.

```text
kathy-harness/
├── src/kathy/
│   ├── agents/
│   │   ├── lead/
│   │   │   └── kathy.py
│   │   ├── subagents/
│   │   │   ├── database_understanding/
│   │   │   ├── text_to_sql/
│   │   │   ├── analytics/
│   │   │   ├── report_generation/
│   │   │   ├── document_ingestion/
│   │   │   ├── evidence_retrieval/
│   │   │   ├── correspondence/
│   │   │   └── monitoring/
│   │   ├── registry.py
│   │   └── factory.py
│   ├── runtime/
│   │   ├── workflows/
│   │   ├── jobs/
│   │   ├── hooks/
│   │   ├── middleware/
│   │   └── models/
│   ├── skills/
│   ├── knowledge/
│   │   ├── catalog/
│   │   ├── documents/
│   │   └── retrieval/
│   ├── memory/
│   │   ├── working/
│   │   ├── company/
│   │   ├── user/
│   │   └── history/
│   ├── tools/
│   │   ├── registry.py
│   │   ├── database/
│   │   ├── analytics/
│   │   ├── documents/
│   │   ├── reporting/
│   │   ├── monitoring/
│   │   └── mcp/
│   ├── schemas/
│   └── config/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── smoke/
├── pyproject.toml
└── README.md
```

## Module Overview

| Namespace | Responsibility |
| --- | --- |
| `kathy.agents` | Define the lead agent and specialists, register their capabilities, and construct configured instances. |
| `kathy.runtime` | Coordinate workflows, background jobs, model selection, lifecycle hooks, and execution policies. |
| `kathy.skills` | Provide reusable procedures for tasks such as variance analysis, source reconciliation, and executive reporting. |
| `kathy.knowledge` | Maintain the searchable company catalog and document index with source references and permissions. |
| `kathy.memory` | Manage working state, approved business definitions, personal preferences, and job history. |
| `kathy.tools` | Register and invoke native tools, source connectors, and approved external integrations. |
| `kathy.schemas` | Define validated contracts for assignments, task results, evidence, progress events, and deliverables. |
| `kathy.config` | Configure business profiles, connectors, model providers, limits, and reporting defaults. |

Each specialist can keep its prompt, input and output schemas, and agent-specific instructions together. Shared procedures belong in `kathy.skills`. Tools remain independently callable and do not import agent implementations.

### Knowledge and memory

| Component | What it holds | How it changes |
| --- | --- | --- |
| Company knowledge base | Data dictionaries, schema metadata, policies, reports, project records, and source locations | Ingestion refreshes changed sources and synchronizes permissions. |
| Company memory | Approved terminology, KPI formulas, fiscal calendars, currencies, entity hierarchies, and reporting rules | Business stewards review, test, and publish versioned definitions for the relevant business unit. |
| User memory | Preferred report format, level of detail, and working preferences | Users manage preferences and retention within company policy. |
| Working memory | Current question, filters, selected definitions, task status, and interim results | Checkpoints preserve progress across interruptions and clarification requests. |
| Job history | Completed runs, evidence references, calculation records, and linked report revisions | Access and retention policies govern later review and reuse. |

For example, a lending analyst may clarify that *active accounts exclude written-off loans*. Kathy can record the clarification as a proposed rule. A steward checks its effect on trusted reports before publishing it to company memory. Existing reports retain the definition version used when they ran.

### Tools and integrations

The tool registry describes each operation, its input and output schemas, and the permissions it requires. The runtime checks access on every invocation, including calls made after a job resumes.

| Tool family | Representative operations |
| --- | --- |
| Database and BI | Inspect authorized schemas, retrieve metric metadata, validate SQL, execute bounded read-only queries, and check freshness. |
| Analytics | Compare periods, calculate contributions, reconcile totals, and check for missing or duplicate observations. |
| Documents and evidence | Parse files, run OCR, index changes, search accessible passages, and resolve citations to source pages. |
| Reporting | Render tables and charts, apply templates, and create versioned reports or correspondence drafts. |
| Monitoring | Evaluate thresholds, compare observations with baselines, and route exceptions to configured recipients. |
| Model Context Protocol (MCP) | Discover and call approved external tools through configured MCP servers. |

### Runtime and lifecycle

- **Workflows** define task dependencies, parallel work, review points, and completion criteria.
- **Jobs** track queued, running, paused, completed, failed, and cancelled assignments. Checkpoints let workers resume from the last successful step.
- **Middleware** enforces permissions, read-only query policies, result limits, timeouts, and retry budgets.
- **Hooks** record task progress, tool outcomes, model usage, and warehouse costs without logging sensitive result rows.
- **Models** select configured providers and model settings for each task.

---

## Example Workflow

> What drove the change in loans 30 or more days past due this quarter?

1. **Kathy** confirms whether the user means the overdue balance or the delinquency rate, then resolves the quarter and comparison period.
2. **Database understanding** checks the quarter-end snapshots and joins. **Text-to-SQL** prepares the query using the approved definition.
3. **The runtime** validates the query and executes it with read-only access. **Analytics** calculates the change and reconciles product contributions to the portfolio total.
4. **Evidence retrieval** finds a dated collections update. Kathy checks whether its dates and affected regions match the observed change.
5. **Report generation** presents the breakdown, cites the update, and identifies any explanation that still needs verification.

A follow-up such as *“Turn this into a one-page risk committee brief”* creates a linked revision. The runtime rechecks access, scope, source versions, and freshness before reusing prior results.

---

## Technology Stack

| Technology | Intended use |
| --- | --- |
| Python 3.13+ | Package implementation |
| LangChain | Agent construction, model adapters, and tool integration |
| LangGraph | Stateful workflows, delegation, checkpoints, and resumption |
| Pydantic v2 | Configuration, task contracts, and structured results |
| MCP | Optional external tool integration |
| uv | Python dependencies and workspace management |

## Installation

Once `kathy-harness` is registered in the backend uv workspace, run the following from the repository root.

```bash
cd backend
uv sync --package kathy-harness
```

## Public Interface

The proposed Python interface groups the lead agent, specialist registry, runtime, and supporting services under the `kathy` namespace.

```python
from kathy.agents.lead.kathy import KathyLeadAgent
from kathy.agents.registry import AgentRegistry
from kathy.knowledge import KnowledgeBase
from kathy.memory import MemoryManager
from kathy.runtime import KathyRuntime
from kathy.tools.registry import ToolRegistry
```

## Design Principles

- **One accountable lead.** Kathy owns the final answer and resolves disagreements between specialists.
- **Explicit evidence.** Keep measured changes, documented events, and possible explanations distinct.
- **Configurable business domains.** Supply metrics, calendars, hierarchies, and templates through versioned business profiles.
- **Independent tools.** Keep connectors and calculations reusable across agents, workflows, and tests.
- **Human oversight.** Require review for shared business definitions and outbound correspondence.

## Testing

| Layer | Representative checks |
| --- | --- |
| Unit | Metric formulas, SQL validation, routing, permissions, and citation formatting |
| Integration | Query results against trusted reports, document access revocation, checkpoint recovery, and memory isolation |
| Smoke | Submit a question, inspect progress, retrieve a sourced brief, and request a linked revision |

Once the test suites are available, run them from the backend directory.

```bash
uv run pytest packages/kathy-harness/tests
uv run pytest packages/kathy-harness/tests/unit
uv run pytest packages/kathy-harness/tests/integration
uv run pytest packages/kathy-harness/tests/smoke
```

## Development Status

| Phase | Planned scope |
| --- | --- |
| 1 · Lending analytics | One lending unit, a curated warehouse, 8–12 approved KPIs, and background reports checked against trusted figures. |
| 2 · Multi-source intelligence | Document synchronization, cited evidence, governed memory, reusable reports, and correspondence drafts. |
| 3 · Enterprise expansion | Additional business units, scheduled reporting, exception monitoring, and cost controls. |

## License

`kathy-harness` is part of Kathy and follows the license in the repository root.
