# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Mealie is a self-hosted recipe manager, meal planner, and shopping list application. FastAPI backend (Python 3.12), Nuxt 4 frontend (Vue 3 + TypeScript), SQLAlchemy ORM (SQLite default, PostgreSQL optional).

- **Development:** Frontend (port 3000) and backend (port 9000) run as separate processes
- **Production:** Frontend is statically generated and served via FastAPI's SPA module in a single container

## Commands

All commands use [Task](https://taskfile.dev/) (`Taskfile.yml`):

```bash
task setup              # Install all deps (Python + Node)
task dev:services       # Start Postgres & Mailpit containers
task py                 # Start FastAPI backend (port 9000)
task ui                 # Start Nuxt frontend (port 3000)
task docs               # Start MkDocs docs server

task dev:generate       # REQUIRED after Pydantic schema changes — generates TS types, schema exports, test helpers

task py:test            # pytest (supports: task py:test -- -k test_name)
task py:check           # Format + lint + type-check + test
task py:format          # Ruff format
task py:lint            # Ruff check
task py:mypy            # Type checking
task py:migrate -- "description"  # Generate Alembic migration

task ui:test            # Vitest frontend tests
task ui:check           # Frontend lint + test

task docker:prod        # Build and run production Docker compose
```

Always use `uv` for Python commands (`uv run python`, `uv run pytest`), not bare `python`/`pip`.

## Architecture

**Repository-Service-Controller pattern:**
- **Controllers** (`mealie/routes/`): 57 CBV classes via `@controller` decorator, inherit `BaseUserController`/`BaseAdminController`/`BaseCrudController`
- **Services** (`mealie/services/`): business logic, inherit `BaseService`
- **Repositories** (`mealie/repos/`): data access via `AllRepositories` factory (~30 `cached_property` repos)

**Multi-tenancy:** Group → Household hierarchy. Repos auto-filter by `group_id`/`household_id` (`repository_factory.py:110-119`).

**DI:** FastAPI `Depends()` everywhere. Sessions via `Depends(generate_session)`, repos via `Depends(get_repositories)`, settings via `get_app_settings()` (cached singleton).

**Schemas:** Pydantic models in `mealie/schema/` with `*Create`, `*Update`, `*In`, `*Out` suffixes. TypeScript types auto-generated — never edit `frontend/app/lib/api/types/` manually.

**Auth:** JWT tokens + strategy pattern: `CredentialsProvider`, `LDAPProvider`, `OpenIDProvider` (`mealie/core/security/providers/`).

## Key Constraints

- Run `task dev:generate` after any Pydantic schema change
- Never manually edit generated files (`frontend/app/lib/api/types/`, schema `__init__.py`)
- Only modify `en-US` locale files — other locales managed via Crowdin
- Repos are group/household-scoped — wrong IDs cause silent 404s
- Use `session_context()` for non-request DB access, never create sessions manually

## Testing

- Fixtures in `tests/fixtures/`, use `api_client` fixture for integration tests
- Follow patterns in `tests/integration_tests/` and `tests/unit_tests/`
- Run `task py:check` and `task ui:check` before submitting PRs

## Architecture decisions

All architectural decisions live in `docs/decisions/`. Read the latest 3–5 before proposing structural changes.

## Architecture model

- LikeC4 sources in `docs/architecture/*.c4`.
- Query via the `likec4` MCP server before proposing structural changes — do not re-derive from source.
- Use the `likec4-dsl` skill for authoring; structural code changes must update the matching `.c4` view in the same commit.

## Architecture docs

Formal architecture documentation lives in [`docs/arc42/`](docs/arc42/):

| Chapter | File |
|---|---|
| 1. Introduction and Goals | [`01-introduction-and-goals.md`](docs/arc42/01-introduction-and-goals.md) |
| 3. Context and Scope | [`03-context-and-scope.md`](docs/arc42/03-context-and-scope.md) |
| 5. Building Block View | [`05-building-block-view.md`](docs/arc42/05-building-block-view.md) |
| 9. Architecture Decisions | [`09-architecture-decisions.md`](docs/arc42/09-architecture-decisions.md) |

System-level overview (Sumner/Chesser format): [`SYSTEM_OVERVIEW.md`](SYSTEM_OVERVIEW.md)

Import dependency graph: [`docs/architecture/grimp.dot`](docs/architecture/grimp.dot)
