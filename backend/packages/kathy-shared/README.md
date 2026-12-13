````markdown
# Kathy Shared

Shared infrastructure, configuration, utilities, and foundational components for Kathy, the Intelligent Business Intelligence Agent.

The `kathy-shared` package provides a common foundation for all Kathy modules, services, agents, and applications, ensuring consistent configuration, database access, error handling, and logging across the platform.

## Installation

Install the package in editable mode from the Kathy project root.

### Using uv

```bash
uv pip install -e backend/modules/kathy-shared
```

### Using pip

```bash
pip install -e backend/modules/kathy-shared
```

### Development Installation

To install the package along with development dependencies, use either of the following commands.

**Using uv**

```bash
uv pip install -e "backend/modules/kathy-shared[dev]"
```

**Using pip**

```bash
pip install -e "backend/modules/kathy-shared[dev]"
```

## Features

- Centralized application settings and configuration management.
- Environment-specific configuration and environment variable loading.
- Structured logging with `structlog`.
- Database connectivity, connection pooling, and session management.
- Shared database models and SQLAlchemy utilities.
- Custom exceptions and standardized error handling.
- Shared Pydantic schemas and data validation utilities.
- Common constants, enumerations, and type definitions.
- Reusable utility functions and helper components.

## Design Principles

- **Reusability** — Provide common components across all Kathy modules and applications.
- **Consistency** — Standardize configuration, logging, database access, and error handling.
- **Modularity** — Keep individual components independent and easy to maintain.
- **Loose Coupling** — Avoid dependencies on application-specific business logic and agent implementations.
- **Extensibility** — Support new modules, services, and integrations as Kathy evolves.

## Requirements

- Python 3.13+
````