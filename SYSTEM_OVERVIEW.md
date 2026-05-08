# System Overview

> Audience: a senior engineer new to this system. Drafted by an LLM, requires human review.
>
> This document follows the canonical Sumner/Chesser structure (CORE ANALYSIS, SYSTEM DESIGN, LEGACY ASSESSMENT) and adds lecture-specific extensions: cross-cutting concerns, technical-concern hotspots, open questions, file citations, and UNVERIFIED tags.

## CORE ANALYSIS (Required)

### Language, framework, and primary dependencies

Mealie is a **self-hosted recipe manager, meal planner, and shopping list application** written in **Python 3.12** (backend) and **TypeScript / Vue 3** (frontend). The backend uses **FastAPI** (`mealie/app.py:14`) served by **Uvicorn** (`mealie/main.py:8`). The frontend is a **Nuxt 4** application (`frontend/package.json:1-5`) using **Vuetify 4** for the component library (`frontend/package.json:37`). Data persistence uses **SQLAlchemy 2.0** (`pyproject.toml:14`) with **Alembic** for migrations (`mealie/alembic/`), supporting both **SQLite** (default) and **PostgreSQL** (`mealie/core/settings/settings.py:205`).

Key external dependencies:
- **OpenAI SDK** (`openai==2.33.0`, `pyproject.toml:45`) — powers AI ingredient parsing, recipe-from-image, and audio transcription (`mealie/services/openai/openai.py:10-12`)
- **recipe-scrapers** (`recipe-scrapers==15.11.0`, `pyproject.toml:42`) — extracts structured recipe data from URLs (`mealie/services/scraper/recipe_scraper.py:31`)
- **Apprise** (`apprise==1.10.0`, `pyproject.toml:17`) — multi-provider notification delivery (webhooks, push notifications) (`mealie/services/event_bus_service/event_bus_listeners.py`)
- **python-ldap** (`python-ldap==3.4.5`, `pyproject.toml:30`) — LDAP authentication (`mealie/core/security/providers/ldap_provider.py`)
- **Authlib** (`authlib==1.7.0`, `pyproject.toml:39`) — OIDC authentication (`mealie/core/security/providers/openid_provider.py`)
- **ingredient-parser-nlp** (`ingredient-parser-nlp==2.6.0`, `pyproject.toml:49`) — local NLP-based ingredient parsing (no LLM required)
- **yt-dlp** (`yt-dlp==2026.3.17`, `pyproject.toml:48`) — extracts video metadata for recipe scraping; the scraper strategy uses yt-dlp extractors to detect video URLs (`mealie/services/scraper/scraper_strategies.py:12,49-51`)
- **paho-mqtt** (`paho-mqtt==1.6.1`, `pyproject.toml:41`) — UNVERIFIED: no imports of `paho` or `mqtt` found in `mealie/`. Possibly used transitively by Apprise for MQTT notification targets, or it is an unused dependency

### Design patterns

**Repository-Service-Controller (RSC):** The backend follows a three-tier pattern:
- **Controllers** (`mealie/routes/`) — 57 controller classes inherit from `BaseUserController`, `BaseAdminController`, or `BaseCrudController` (`mealie/routes/_base/base_controllers.py:132-215`). They use a class-based-view (CBV) decorator adapted from `fastapi-utils` (`mealie/routes/_base/controller.py:20-34`).
- **Services** (`mealie/services/`) — business-logic layer inheriting from `BaseService` (`mealie/services/_base_service/__init__.py:5-9`), which provides access to settings, directories, and logger.
- **Repositories** (`mealie/repos/`) — data-access layer composed into `AllRepositories` (`mealie/repos/repository_factory.py:102-385`), a factory providing `cached_property` accessors for ~30 typed repository instances. The generic base is `RepositoryGeneric[Schema, Model]` (`mealie/repos/repository_generic.py:36-40`).

**Multi-tenancy:** All data is scoped to **groups** and **households**. Groups contain multiple households; households own recipes, meal plans, and shopping lists. The scoping is enforced at the repository level via `group_id` and `household_id` filters passed to `AllRepositories.__init__` (`mealie/repos/repository_factory.py:110-119`). Admin controllers bypass this filter (`mealie/routes/_base/base_controllers.py:185-189`).

**Dependency injection:** FastAPI's `Depends()` is used throughout. Controllers declare DI fields as class attributes (`mealie/routes/_base/base_controllers.py:33-35`). Sessions are injected via `Depends(generate_session)` (`mealie/db/db_setup.py:65-79`); for non-request contexts, `session_context()` provides a context manager (`mealie/db/db_setup.py:48-62`).

### Data models and API design

**Pydantic schemas** in `mealie/schema/` follow a suffix convention: `*Create`, `*Update`, `*In` (request), `*Out` (response) (`mealie/schema/`). TypeScript types are **auto-generated** from these schemas via `task dev:generate` (`dev/code-generation/main.py`).

**SQLAlchemy models** in `mealie/db/models/` mirror the domain hierarchy: `recipe/`, `users/`, `group/`, `household/`, `labels.py`. The base class is `SqlAlchemyBase` (`mealie/db/models/_model_base.py`).

**API routes** mount under `/api` (`mealie/routes/__init__.py:3`) with sub-routers for each domain: `auth`, `recipe`, `groups`, `households`, `admin`, `parser`, `comments`, `organizers`, `shared`, `unit_and_foods`, `users`, `validators`, `explore` (`mealie/routes/__init__.py:5-17`).

### Architecture diagram

```mermaid
graph TB
    subgraph "External Actors"
        Browser["Browser / Mobile"]
        ExtURL["Recipe Websites"]
        OpenAIAPI["OpenAI-compatible API"]
        SMTP["SMTP Server"]
        LDAP["LDAP / OIDC Provider"]
        Apprise["Apprise Targets<br/>(webhooks, push, etc.)"]
    end

    subgraph "Mealie Application"
        subgraph "Frontend (Nuxt 4 / Vue 3)"
            NuxtApp["Nuxt SPA<br/>frontend/app/"]
            APIClient["API Clients<br/>frontend/app/lib/api/"]
        end

        subgraph "Backend (FastAPI / Python 3.12)"
            Routes["Controllers<br/>mealie/routes/"]
            Services["Services<br/>mealie/services/"]
            Repos["Repositories<br/>mealie/repos/"]
            Schemas["Schemas (Pydantic)<br/>mealie/schema/"]
            Core["Core (settings, security, DI)<br/>mealie/core/"]
            Pkgs["Utilities<br/>mealie/pkgs/"]
            Scheduler["Scheduler<br/>mealie/services/scheduler/"]
        end

        subgraph "Data Layer"
            SQLite["SQLite"]
            Postgres["PostgreSQL"]
            Alembic["Alembic Migrations<br/>mealie/alembic/"]
            FileStore["Filesystem<br/>(recipe images, backups)"]
        end
    end

    Browser --> NuxtApp
    NuxtApp --> APIClient
    APIClient -->|HTTP /api/*| Routes

    Routes --> Services
    Services --> Repos
    Repos --> SQLite
    Repos --> Postgres

    Services -->|recipe-scrapers| ExtURL
    Services -->|OpenAI SDK| OpenAIAPI
    Services -->|Apprise| Apprise
    Services -->|SMTP| SMTP
    Core -->|LDAP / OIDC| LDAP

    Alembic --> SQLite
    Alembic --> Postgres
    Services --> FileStore
    Scheduler --> Services
```

---

## SYSTEM DESIGN (Required)

### Central modules and how they link

**Entry point:** `mealie/app.py` creates the FastAPI application, adds middleware (CORS, GZip, Session, Locale), registers route routers, and starts the scheduler during the lifespan hook (`mealie/app.py:54-97`). Production entry is `mealie/main.py` which runs Uvicorn with settings-driven configuration (`mealie/main.py:7-19`).

**Route layer (`mealie/routes/`):** Each domain subfolder contains a router and one or more controller classes. Controllers are decorated with `@controller(router, "/path")` (`mealie/routes/_base/controller.py:20`), which converts them into class-based views with FastAPI DI. The base controllers provide `self.repos`, `self.user`, `self.session`, `self.settings`, `self.t` (translator) (`mealie/routes/_base/base_controllers.py:32-78`). `BaseCrudController` adds an `event_bus` dependency for publishing domain events (`mealie/routes/_base/base_controllers.py:192-215`).

**Service layer (`mealie/services/`):** Key services:
- `OpenAIService` — wraps the `AsyncOpenAI` client, loads prompts from `mealie/services/openai/prompts/`, returns typed Pydantic responses via `response_format` (Structured Outputs) (`mealie/services/openai/openai.py:100-259`).
- `RecipeScraper` — orchestrates URL-to-recipe extraction using the `recipe-scrapers` library and `extruct` (`mealie/services/scraper/scraper.py:25-50`).
- `EventBusService` — dispatches domain events to `AppriseEventListener` and `WebhookEventListener` via FastAPI `BackgroundTasks` (`mealie/services/event_bus_service/event_bus_service.py:42-105`).
- `SchedulerService` / `SchedulerRegistry` — registers daily, hourly, and minutely background tasks (e.g. purge tokens, fire webhooks, reset locked users) (`mealie/app.py:126-146`).

**Repository layer (`mealie/repos/`):** `AllRepositories` (`mealie/repos/repository_factory.py:102`) is the single entry point for all data access. It composes ~30 typed repositories as `cached_property` members. Each repository is parameterized by `[Schema, Model]` and automatically scopes queries to the caller's `group_id` / `household_id`. Two generic bases: `GroupRepositoryGeneric` (group-scoped) and `HouseholdRepositoryGeneric` (household-scoped) (`mealie/repos/repository_generic.py`).

**Schema layer (`mealie/schema/`):** Pydantic models organized by domain (`recipe/`, `user/`, `group/`, `household/`, `openai/`, etc.). The base class `MealieModel` (`mealie/schema/_mealie/mealie_model.py`) provides ORM-to-Pydantic conversion. Schemas reference SQLAlchemy models for `model_config` ORM mode.

**Database layer (`mealie/db/`):** `db_setup.py` creates the engine and `SessionLocal` factory (`mealie/db/db_setup.py:33-42`). `init_db.py` runs Alembic migrations on startup and seeds default group/household/user (`mealie/db/init_db.py:30-40`). SQLite uses WAL mode when configured (`mealie/db/db_setup.py:15-29`).

**Core (`mealie/core/`):** `AppSettings` (pydantic-settings) is a singleton accessed via `get_app_settings()` (`mealie/core/config.py`). It covers DB, SMTP, LDAP, OIDC, OpenAI, TLS, and security configuration (`mealie/core/settings/settings.py:107-468`). Security providers implement a strategy pattern: `CredentialsProvider`, `LDAPProvider`, `OpenIDProvider` — selected at login time based on settings (`mealie/core/security/security.py:21-28`).

**Pkgs (`mealie/pkgs/`):** Standalone utilities with zero imports from other Mealie packages: `cache`, `i18n`, `img` (Pillow helpers), `safehttp` (SSRF-safe httpx transport), `stats`.

### Sequence diagram: Recipe import from URL

```mermaid
sequenceDiagram
    actor User
    participant Browser as Frontend (Nuxt)
    participant API as RecipeController<br/>mealie/routes/recipe/
    participant Scraper as RecipeScraper<br/>mealie/services/scraper/
    participant ExtSite as External Recipe Site
    participant Repo as AllRepositories<br/>mealie/repos/
    participant DB as SQLite / PostgreSQL
    participant EventBus as EventBusService

    User->>Browser: Paste URL, click "Import"
    Browser->>API: POST /api/recipes/create/url
    API->>Scraper: create_from_html(url)
    Scraper->>ExtSite: HTTP GET (via httpx / curl-cffi)
    ExtSite-->>Scraper: HTML
    Scraper->>Scraper: recipe-scrapers + extruct parse
    Scraper-->>API: Recipe + ScrapedExtras
    API->>Repo: recipes.create(recipe)
    Repo->>DB: INSERT
    DB-->>Repo: OK
    Repo-->>API: Recipe (persisted)
    API->>EventBus: dispatch(RECIPE_CREATED)
    EventBus-->>EventBus: BackgroundTask → Apprise / Webhooks
    API-->>Browser: 201 Created + recipe slug
    Browser-->>User: Redirect to recipe page
```

### Sequence diagram: AI ingredient parsing

```mermaid
sequenceDiagram
    actor User
    participant Browser as Frontend
    participant API as IngredientParserController<br/>mealie/routes/parser/
    participant OpenAISvc as OpenAIService<br/>mealie/services/openai/
    participant OpenAIAPI as OpenAI API

    User->>Browser: Enter ingredients, click "AI Parse"
    Browser->>API: POST /api/parser/ingredients
    API->>OpenAISvc: get_response(prompt, ingredients, response_schema)
    OpenAISvc->>OpenAISvc: Load prompt from prompts/*.txt
    OpenAISvc->>OpenAIAPI: chat.completions.parse(response_format=schema)
    OpenAIAPI-->>OpenAISvc: ChatCompletion (structured JSON)
    OpenAISvc->>OpenAISvc: response_schema.parse_openai_response()
    OpenAISvc-->>API: Typed Pydantic result
    API-->>Browser: 200 + parsed ingredients JSON
    Browser-->>User: Display parsed ingredients
```

---

## LEGACY ASSESSMENT (If applicable)

### Inconsistencies in architectural patterns

1. **Schema-to-DB coupling violates layering.** Pydantic schemas in `mealie/schema/` import SQLAlchemy models from `mealie/db/models/`. For example, `mealie/schema/_mealie/mealie_model.py:15` imports `SqlAlchemyBase`, `mealie/schema/recipe/recipe_tool.py:5` imports `RecipeModel` and `Tool`, `mealie/schema/recipe/recipe.py:18` imports `User`, and `mealie/schema/user/user.py:11` imports `RecipeModel`. In a strict layered architecture, schemas (DTOs) should not depend on the database layer; the direction should be reversed or mediated by mappers. This creates a bidirectional dependency between `mealie/schema/` and `mealie/db/`.

2. **Repository-to-service upward dependency.** The generic repository base (`mealie/repos/repository_generic.py:28`) and `mealie/repos/repository_recipes.py:30` both import `QueryFilterBuilder` from `mealie/services/query_filter/builder.py`. Additionally, `mealie/repos/seed/seeders.py:12` imports `MultiPurposeLabelService` from `mealie/services/`. In a clean RSC stack, repositories should not depend on the service layer — this is an upward dependency.

3. **Service-to-controller upward dependency.** The scheduler task `mealie/services/scheduler/tasks/delete_old_checked_shopping_list_items.py:7` imports `publish_list_item_events` from `mealie/routes/households/controller_shopping_lists.py`. A service-layer module importing from the route/controller layer is a layering violation.

4. **Core-to-repository dependency.** The security providers in `mealie/core/security/providers/` import from `mealie/repos/` (e.g. `auth_provider.py:8`, `credentials_provider.py:11`, `openid_provider.py:11`). Since `mealie/core/` is intended as cross-cutting infrastructure, this creates a dependency on the data-access layer that limits reusability.

### Deviations from framework conventions

5. **Class-based views are non-standard FastAPI.** The CBV decorator in `mealie/routes/_base/controller.py` is adapted from `fastapi-utils` and involves significant metaclass-like manipulation of `__init__`, `__signature__`, and route registration (`controller.py:66-166`). While functional, this diverges from FastAPI's idiomatic function-based route handlers and makes the DI wiring harder to follow. The file itself notes "This is sort of a hack and causes unexpected behavior" (`controller.py:162`).

6. **Mixed authentication strategies without a unified interface.** Authentication providers (`CredentialsProvider`, `LDAPProvider`, `OpenIDProvider`) share a base class `AuthProvider` (`mealie/core/security/providers/auth_provider.py`), but the selection logic in `get_auth_provider` (`mealie/core/security/security.py:21-28`) only dispatches to LDAP or credentials — OIDC is handled via a separate route flow. This suggests the strategy pattern is incomplete.

### Distinctions between old and new architectural approaches

7. **Notification system dualism.** The `EventBusService` (`mealie/services/event_bus_service/`) dispatches events to both Apprise-based listeners (modern, multi-provider) and raw webhook listeners (older, `requests.post` based in `mealie/routes/households/controller_group_recipe_actions.py:82`). These two notification paths coexist without a clear deprecation boundary.

8. **Two ingredient-parsing paths.** Ingredients can be parsed via the local NLP parser (`ingredient-parser-nlp`) or the OpenAI service. The NLP path requires no external API but is less accurate; the OpenAI path requires an API key and incurs cost. Both coexist in `mealie/routes/parser/` but the routing decision between them is settings-driven, not capability-driven.

---

## Cross-cutting concerns

**Authentication and authorization:** JWT-based token auth (`mealie/core/security/security.py:31-40`) with three provider strategies: credentials (bcrypt, `mealie/core/security/hasher.py`), LDAP (`mealie/core/security/providers/ldap_provider.py`), and OIDC (`mealie/core/security/providers/openid_provider.py`). Route-level authorization is enforced via `Depends(get_current_user)` or `Depends(get_admin_user)` in controller base classes (`mealie/routes/_base/base_controllers.py:139, 182`). Login lockout is configurable (`mealie/core/settings/settings.py:186-188`).

**Logging:** Centralized via `get_logger()` in `mealie/core/root_logger.py`, with custom log configuration support (`mealie/core/logger/config.py`). Log level is configurable via `LOG_LEVEL` env var (`mealie/core/settings/settings.py:103`).

**Configuration:** Single `AppSettings` class using `pydantic-settings` with env-var binding, secret file support (`/run/secrets`), and nested delimiters (`mealie/core/settings/settings.py:107-458`). Accessed globally via cached `get_app_settings()` (`mealie/core/config.py`).

**Error handling:** A debug handler is registered in development mode (`mealie/routes/handlers.py`). Registered exceptions map exception types to translated error messages (`mealie/core/exceptions.py`, consumed at `mealie/routes/_base/base_controllers.py:146-150`).

**Internationalization:** Backend translations in `mealie/lang/messages/` with a `Translator` provider injected via DI (`mealie/routes/_base/base_controllers.py:34`). Frontend translations managed via `@nuxtjs/i18n` with Crowdin for non-English locales (`frontend/app/lang/`).

## Technical-concern hotspots

- **`mealie/repos/repository_generic.py`** — the generic repository base is ~400 lines handling pagination, filtering, search, ordering, and soft-delete across all entities. Its import of `QueryFilterBuilder` from the services layer is a layering smell.
- **`mealie/routes/_base/controller.py`** — the CBV decorator involves complex signature rewriting and route allocation, acknowledged as a "hack" in comments. All 57 controllers depend on this mechanism.
- **`mealie/services/openai/openai.py`** — the sole boundary to the OpenAI SDK. Uses provider-specific `response_format=` (Structured Outputs), which will not work with non-OpenAI providers behind a gateway without adaptation.
- **`mealie/repos/repository_factory.py`** — 385-line god-factory with ~30 `cached_property` repository accessors. Any new entity type requires editing this file.

## Open questions for human architects

- What is the intended use of `paho-mqtt` (`pyproject.toml:41`)? No imports from `paho` were found in `mealie/`. UNVERIFIED: it may be an unused or planned dependency.
- `yt-dlp` is used in `mealie/services/scraper/scraper_strategies.py:12` for video URL detection. Is this tested? No test file was found during this pass.
- Is the `mealie/middleware/` package (`locale_context.py`) intended to grow, or should locale handling move into `mealie/core/`?
- The `mealie/scripts/` directory exists but was not explored in depth. UNVERIFIED: it likely contains CLI utilities for data migration or maintenance.
