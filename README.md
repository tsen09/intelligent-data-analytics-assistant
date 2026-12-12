<p align="center">
    <picture>
        <source
            media="(prefers-color-scheme: dark)"
            srcset="./.github/assets/kathy-professional-avatar-logo-dark.png">
        <img
            src="./.github/assets/kathy-professional-avatar-logo.png"
            alt="Kathy"
            width="400">
    </picture>
</p>

<h1 align="center">Kathy · Enterprise Business Intelligence Agent</h1>

<p align="center"><strong>Install once. Grow with your business.</strong></p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-In%20Development-orange?style=flat-square" alt="Development Status">
  <img src="https://img.shields.io/badge/Python-3.13%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangChain-1C3C3C?style=flat-square&logo=langchain&logoColor=white" alt="LangChain">
  <img src="https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square&logo=langgraph&logoColor=white" alt="LangGraph">
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/uv-DE5FE9?style=flat-square&logo=uv&logoColor=white" alt="uv">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Agentic%20AI-111E2C?style=flat-square" alt="Agentic AI">
  <img src="https://img.shields.io/badge/Multi--Agent%20System-126A66?style=flat-square" alt="Multi-Agent System">
  <img src="https://img.shields.io/badge/Business%20Intelligence-111E2C?style=flat-square" alt="Business Intelligence">
  <img src="https://img.shields.io/badge/RAG-126A66?style=flat-square" alt="Retrieval-Augmented Generation">
  <img src="https://img.shields.io/badge/Text--to--SQL-111E2C?style=flat-square" alt="Text-to-SQL">
  <img src="https://img.shields.io/badge/MCP-126A66?style=flat-square" alt="Model Context Protocol">
  <img src="https://img.shields.io/github/license/tsen09/intelligent-data-analytics-assistant?style=flat-square&color=126A66" alt="License">
</p>

<p align="center">
  <a href="#how-kathy-works">How it works</a> ·
  <a href="#specialist-agents">Agents</a> ·
  <a href="#knowledge-and-memory">Memory</a> ·
  <a href="#use-cases">Use cases</a> ·
  <a href="#roadmap">Roadmap</a> ·
  <a href="#setup-and-usage">Setup</a>
</p>

**Kathy** is an open-source AI agent for enterprise business intelligence. It combines operational data with company reports, project documentation, and management commentary to help leaders understand what changed, check the evidence, and decide where to investigate.

Ask Kathy for a one-time analysis or schedule a recurring brief. Kathy coordinates specialist agents, runs the work in the background, and returns a report with charts, source references, and open questions. A follow-up can take the analysis further or turn the findings into a draft memo or directive.

> **Development status** — Kathy is under active development. This README describes the target architecture and planned workflows. The [roadmap](#roadmap) outlines the delivery phases.

## How Kathy works

| Trigger | Example | Deliverable |
| --- | --- | --- |
| **On demand** | “Which product lines contributed most to the margin decline?” | A breakdown by product with the assumptions behind each calculation |
| **Scheduled** | “Prepare the lending review before each quarterly risk meeting.” | A recurring brief based on the latest approved data and commentary |
| **Threshold or anomaly** | “Flag any region where the claims backlog exceeds our service target.” | An alert with the affected region, comparison period, and supporting evidence |

**Kathy is the lead agent.** It clarifies the question, identifies the audience and reporting period, selects the tools and specialists needed, and assembles the final response. A policy lookup may require only document retrieval. A portfolio review may also require database queries, variance analysis, and a report.

**The execution harness manages the work.** It schedules tasks, enforces permissions, and saves checkpoints so jobs can continue after the user leaves chat. Users can check progress, respond to clarification requests, and return to the completed report. Follow-up requests can reuse the original scope and produce a linked revision.

```mermaid
flowchart TD
    A["Chat request"] --> D["Kathy · Lead agent"]
    B["Reporting schedule"] --> D
    C["Monitoring event"] --> D
    D --> E["Execution harness"]
    E --> F["Data and analytics agents"]
    E --> G["Document and evidence agents"]
    F --> H["Reconciled findings and sources"]
    G --> H
    H --> I["Report and correspondence agents"]
    I --> J["Stakeholder brief or draft for review"]
```

### Specialist agents

| Agent | Responsibility |
| --- | --- |
| **Database understanding** | Identify approved schemas, what each row represents, valid joins, data freshness, and lineage. |
| **Text-to-SQL** | Translate business questions into dialect-specific queries using approved metrics and schema mappings. The harness validates queries before read-only execution. |
| **Analytics** | Calculate trends, segment contributions, and variances against prior periods or plans using reproducible calculations. |
| **Document ingestion** | Parse reports, policies, and project records. Apply optical character recognition (OCR) to scanned pages and retain source versions, page references, and permissions. |
| **Evidence retrieval** | Find relevant passages the user can access and return citations with the document date and location. |
| **Report generation** | Assemble findings into executive briefs, tables, charts, or technical appendices for the intended audience. |
| **Correspondence** | Draft memos, directives, and briefing notes using verified findings, approved policies, and company templates. Flag missing owners or deadlines for human review before distribution. |
| **Monitoring** | Evaluate configured thresholds and anomaly rules, check data freshness, and route exceptions to the responsible stakeholders. |

## Knowledge and memory

Kathy builds a searchable knowledge base from approved sources. As documents change, the ingestion workflow updates the index and preserves the references needed to trace a finding back to its source.

| Context | What Kathy retains | How it changes |
| --- | --- | --- |
| **Company knowledge base** | Reports, project documentation, policies, data dictionaries, and catalog metadata | Scheduled ingestion refreshes approved content and synchronizes access permissions. |
| **Company memory** | Shared terminology, KPI definitions, fiscal calendars, and reporting rules | Business stewards review proposed changes and publish tested, versioned definitions. |
| **User memory** | Preferred report format, level of detail, and working preferences | Users manage their preferences and retention within company policy. |
| **Working memory and job history** | Request scope, selected filters, execution state, evidence, and report revisions | The harness saves progress and applies job access and retention rules. |

For example, a lending analyst might explain that *active accounts exclude written-off loans*. Kathy can record that clarification as a proposed rule. Once the business steward approves it and the team checks its effect on existing reports, the rule becomes available across the relevant business unit.

## Enterprise onboarding

Install the harness and integrate enterprise identity once. For each business unit, configure the supported connectors, reporting rules, and permissions.

1. **Connect** approved warehouses, BI systems, and document repositories.
2. **Discover** available metrics, source relationships, reporting conventions, and data freshness.
3. **Configure** the business profile with approved definitions, entity hierarchies, currencies, exchange-rate rules, and fiscal calendars.
4. **Validate** known answers against trusted reports and test permissions with representative user roles.
5. **Activate** the reporting workflows for authorized users, then reuse the configuration where it applies to additional teams.

## Use cases

### Banking, financial services, and insurance (BFSI)

> What drove the rise in loans 30 or more days past due this quarter?

Kathy compares quarter-end loan balances using the bank’s approved delinquency definition, calculates each product’s contribution to the change, and checks collections reports and project updates for relevant events.

In an **illustrative** portfolio, the delinquency rate rises from 2.40% to 2.76%. Personal loans contribute 20 of the 36 basis points, credit cards contribute 10, and auto loans contribute 6. A project update records a collections delay. The next question is whether the affected regions also account for the rise in personal-loan arrears.

- **Finance** receives a variance breakdown with the reporting period and exposure basis.
- **Risk** receives the segments and regions to investigate, with links to relevant operational commentary.
- **Data teams** can inspect the metric version, source snapshot, filters, and authorized query details.

A follow-up request can turn those findings into a draft memo asking regional lending heads to investigate. An authorized owner reviews the draft before distribution.

### Other industry applications

| Industry | Business question | Evidence |
| --- | --- | --- |
| Retail and e-commerce | Which promotions contributed to lower margins? | Orders, returns, product costs, and promotion plans |
| Manufacturing | Which plants account for rising scrap rates? | Production records, quality logs, and maintenance reports |
| Logistics | Which carriers missed contractual delivery targets? | Shipment milestones, carrier agreements, and exception notes |
| Telecom | Where are service incidents and customer churn rising together? | Network incidents, billing records, and support cases |
| IT and shared services | Which queues account for higher costs and missed service targets? | Service desk events, staffing records, and cost allocations |

## Governance and cost controls

- **Access control** — Apply verified permissions to document retrieval, rows, columns, cached results, and report delivery. Recheck access when someone opens a report.
- **Query safeguards** — Validate SQL against approved sources and enforce read-only connections, timeouts, and row limits.
- **Traceability** — Link figures to metric versions and calculations. Cite supporting documents by date and section or page. Flag stale sources, conflicting definitions, and missing evidence.
- **Cost optimization** — Route routine requests to approved queries where possible. Index changed documents incrementally and reuse results only when permissions, scope, versions, and freshness still match.
- **Operational monitoring** — Limit retries, tool calls, and token usage. Track model and warehouse cost per verified report alongside accuracy and delivery time.

## Roadmap

| Phase | Planned scope | Evaluation |
| --- | --- | --- |
| **1. Lending analytics** | One lending unit, a curated warehouse, 8–12 approved KPIs, and background reporting for finance and technical users | Reconcile figures against a trusted report, test access boundaries, and measure preparation time. |
| **2. Multi-source intelligence** | Document synchronization, cited evidence, governed memory, reusable reports, and correspondence drafts | Verify citations, access revocation, and the review process for shared definitions and drafts. |
| **3. Enterprise expansion** | Additional business units and regions, scheduled reporting, exception monitoring, and cost controls | Measure onboarding effort, delivery reliability, and cost per verified report across domains. |

---

## Setup and usage

Follow these steps to clone, set up, and run Kathy locally.

### Prerequisites

- **Git** – Required to clone the repository.
- **curl** – Required by the setup script to install [uv](https://docs.astral.sh/uv/) automatically if it is not already available.

**Note:** Python 3.13+ and `uv` do not need to be installed beforehand. Kathy's setup script handles their installation automatically.

### 1. Clone the Repository

```bash
git clone https://github.com/tsen09/intelligent-data-analytics-assistant.git
cd intelligent-data-analytics-assistant
```

### 2. Set Up Kathy

Run the setup command to create the Python virtual environment and install the required dependencies using `uv`.

```bash
./kathy.sh setup
```

Alternatively, use the shorthand:

```bash
./kathy.sh -s
```

### 3. Configure the Environment

Before starting Kathy, configure the environment variables.

Create a `.env` file in the project root using the provided example:

```bash
cp .env.example .env
```

Set the appropriate environment in `.env`:

```bash
ENV="development"
```

Kathy automatically loads the corresponding configuration file from `backend/config/`:

| Environment | Configuration file |
|---|---|
| Development | `backend/config/development.sh` |
| Testing | `backend/config/testing.sh` |
| Production | `backend/config/production.sh` |

Update the selected configuration file with the appropriate application and database settings.

### 4. Run Kathy

Start the application:

```bash
./kathy.sh run
```

If the project environment has not been configured, Kathy will prompt you to run the setup automatically.

By default, the application runs at:

```text
http://127.0.0.1:8000
```

### 5. Uninstall Kathy

To remove Kathy's local Python environment and generated build/cache artifacts:

```bash
./kathy.sh --remove
```

Alternatively:

```bash
./kathy.sh -r
```

Kathy will ask for confirmation before proceeding. Enter `y` to confirm or `n` to cancel.

To skip the confirmation prompt:

```bash
./kathy.sh --remove --yes
```

**Note:** Uninstallation preserves your source code, Git history, documentation, environment configuration, and shared system dependencies. It does not uninstall Python, `uv`, or any system-wide database installations.

### CLI Reference

| Command | Description |
|---|---|
| `./kathy.sh setup` | Set up the project environment |
| `./kathy.sh -s` | Set up the project environment (shorthand) |
| `./kathy.sh run` | Start Kathy |
| `./kathy.sh --remove` | Uninstall Kathy |
| `./kathy.sh -r` | Uninstall Kathy (shorthand) |
| `./kathy.sh --remove --yes` | Uninstall Kathy without confirmation |
| `./kathy.sh --version` | Display the project version |
| `./kathy.sh --help` | Display available commands |

---

## Author and license

[Tanmoy Sen](https://github.com/tsen09) created and maintains Kathy. Contributions, bug reports, and feedback on enterprise reporting workflows are welcome.

Kathy is open source. See [LICENSE](./LICENSE) for the applicable terms.
