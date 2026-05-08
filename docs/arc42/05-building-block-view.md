# 5. Building Block View

> arc42 chapter 5 — static structure: packages, their responsibilities, and how they depend on each other.

## Level 1: Package-Level Dependency Diagram

Derived from the import graph in `docs/architecture/grimp.dot` (1575 module-level edges collapsed to package-level). Solid arrows = clean downward dependencies. Dashed red arrows = layering violations.

```mermaid
graph TD
    routes["mealie.routes<br/>(Controllers)"]
    services["mealie.services<br/>(Business logic)"]
    repos["mealie.repos<br/>(Data access)"]
    schema["mealie.schema<br/>(Pydantic DTOs)"]
    db["mealie.db<br/>(SQLAlchemy models,<br/>engine, migrations)"]
    core["mealie.core<br/>(Settings, security, DI)"]
    lang["mealie.lang<br/>(i18n translations)"]
    pkgs["mealie.pkgs<br/>(Standalone utilities)"]

    %% Clean downward dependencies
    routes --> services
    routes --> repos
    routes --> schema
    routes --> core
    routes --> db
    routes --> lang
    routes --> pkgs

    services --> repos
    services --> schema
    services --> core
    services --> db
    services --> lang
    services --> pkgs

    repos --> schema
    repos --> core
    repos --> db
    repos --> lang

    schema --> core
    schema --> lang
    schema --> pkgs

    db --> core
    db --> schema

    core --> schema
    core --> lang

    lang --> pkgs

    %% Layering violations (dashed red)
    services -.->|"⚠ scheduler imports<br/>from routes"| routes
    repos -.->|"⚠ imports QueryFilterBuilder<br/>+ MultiPurposeLabelService"| services
    schema -.->|"⚠ imports SqlAlchemyBase,<br/>ORM models"| db
    db -.->|"⚠ imports from repos"| repos
    db -.->|"⚠ imports from services"| services
    core -.->|"⚠ security providers<br/>import repos"| repos
    core -.->|"⚠ imports from services"| services
    schema -.->|"⚠ imports from services"| services

    style routes fill:#4a90d9,color:#fff
    style services fill:#7b68ee,color:#fff
    style repos fill:#50c878,color:#fff
    style schema fill:#ffa500,color:#fff
    style db fill:#cd5c5c,color:#fff
    style core fill:#daa520,color:#fff
    style lang fill:#87ceeb,color:#000
    style pkgs fill:#98fb98,color:#000
```

## Level 2: Package Descriptions

### `mealie.routes` — Controllers

**Responsibility:** HTTP request handling, input validation, response serialization, authorization enforcement.

**Key types:** `BaseUserController`, `BaseAdminController`, `BaseCrudController` (`mealie/routes/_base/base_controllers.py:132-215`). The `@controller` CBV decorator (`mealie/routes/_base/controller.py:20`) converts classes into FastAPI route handlers.

**Collaborators:** Delegates business logic to `mealie.services`, accesses data via `mealie.repos` (through `self.repos`), validates against `mealie.schema`.

**Sub-domains:** `auth/`, `recipe/`, `groups/`, `households/`, `admin/`, `parser/`, `organizers/`, `users/`, `validators/`, `explore/`, `spa/` (`mealie/routes/__init__.py:5-17`).

---

### `mealie.services` — Business Logic

**Responsibility:** Domain operations that span multiple repositories or require external integrations.

**Key types:** `BaseService` (`mealie/services/_base_service/__init__.py:5-9`), `OpenAIService` (`mealie/services/openai/openai.py`), `RecipeScraper` (`mealie/services/scraper/scraper.py`), `EventBusService` (`mealie/services/event_bus_service/event_bus_service.py:42-105`), `SchedulerService` (`mealie/app.py:126-146`).

**Collaborators:** Reads/writes data through `mealie.repos`, calls external APIs (OpenAI, recipe websites), dispatches events via Apprise.

**Violation:** `mealie/services/scheduler/tasks/delete_old_checked_shopping_list_items.py:7` imports from `mealie.routes` — a service reaching up into the controller layer.

---

### `mealie.repos` — Data Access

**Responsibility:** CRUD operations on SQLAlchemy models, query building, pagination, search, multi-tenant scoping.

**Key types:** `AllRepositories` factory (`mealie/repos/repository_factory.py:102-385`) with ~30 `cached_property` accessors. `RepositoryGeneric[Schema, Model]` (`mealie/repos/repository_generic.py:36-40`). Scoped variants: `GroupRepositoryGeneric`, `HouseholdRepositoryGeneric`.

**Collaborators:** Reads/writes `mealie.db` models, returns `mealie.schema` Pydantic objects.

**Violation:** Imports `QueryFilterBuilder` from `mealie.services.query_filter.builder` (`mealie/repos/repository_generic.py:28`) and `MultiPurposeLabelService` from `mealie.services` (`mealie/repos/seed/seeders.py:12`).

---

### `mealie.schema` — Pydantic DTOs

**Responsibility:** Request/response validation, serialization, ORM ↔ Pydantic conversion. TypeScript types are auto-generated from these schemas (`task dev:generate`).

**Key types:** `MealieModel` base class (`mealie/schema/_mealie/mealie_model.py`). Domain schemas organized under `recipe/`, `user/`, `group/`, `household/`, `openai/`. Naming convention: `*Create`, `*Update`, `*In` (request), `*Out` (response).

**Violation:** Imports SQLAlchemy model classes from `mealie.db.models` for ORM config (`mealie/schema/_mealie/mealie_model.py:15`, `mealie/schema/recipe/recipe.py:18`, `mealie/schema/user/user.py:11`). Also imports from `mealie.services` in some schema files.

---

### `mealie.db` — Database Layer

**Responsibility:** SQLAlchemy engine/session factory, ORM model definitions, Alembic migrations, initial data seeding.

**Key types:** `SqlAlchemyBase` (`mealie/db/models/_model_base.py`), `SessionLocal` factory (`mealie/db/db_setup.py:33-42`), `session_context()` (`mealie/db/db_setup.py:48-62`).

**Collaborators:** Used by `mealie.repos` for persistence. Migrations in `mealie/alembic/`. Startup seeding in `mealie/db/init_db.py:30-40`.

**Violation:** Imports from `mealie.repos` and `mealie.services` (e.g. in `init_db.py` for seed data).

---

### `mealie.core` — Cross-cutting Infrastructure

**Responsibility:** Application settings, security (JWT, auth providers), dependency injection helpers, logging, directory management.

**Key types:** `AppSettings` singleton (`mealie/core/settings/settings.py:107-458`), `get_app_settings()` (`mealie/core/config.py`). Auth providers: `CredentialsProvider`, `LDAPProvider`, `OpenIDProvider` (`mealie/core/security/providers/`).

**Violation:** Security providers import from `mealie.repos` (`auth_provider.py:8`, `credentials_provider.py:11`) and `mealie.services`.

---

### `mealie.lang` — Internationalization

**Responsibility:** Backend translation message files and translator utility.

**Key types:** `Translator` (injected via DI as `self.t` in controllers).

**Collaborators:** Depends only on `mealie.pkgs`.

---

### `mealie.pkgs` — Standalone Utilities

**Responsibility:** Reusable utilities with **zero imports from other Mealie packages**: `cache`, `i18n`, `img` (Pillow helpers), `safehttp` (SSRF-safe httpx transport), `stats`.

**Collaborators:** None within `mealie.*`. This is the only acyclic leaf package.

## Summary of Layering Violations

| From | To | Example | Severity |
|---|---|---|---|
| `schema` → `db` | upward | `mealie_model.py:15` imports `SqlAlchemyBase` | High — bidirectional coupling between schemas and models |
| `repos` → `services` | upward | `repository_generic.py:28` imports `QueryFilterBuilder` | Medium — data layer depends on business layer |
| `services` → `routes` | upward | scheduler task imports from `controller_shopping_lists.py:7` | Medium — service layer depends on controller layer |
| `core` → `repos` | lateral | `auth_provider.py:8` imports from `mealie.repos` | Low — arguable for auth, but limits core reusability |
| `db` → `services` | upward | `init_db.py` imports service-layer seeders | Low — startup-only, not runtime |
| `schema` → `services` | upward | some schema files import service types | Medium — DTOs should not depend on business logic |
