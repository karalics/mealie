# 1. Introduction and Goals

> arc42 chapter 1 — why this system exists, what quality matters most, who cares.

## Business Context

Mealie is a **self-hosted recipe manager, meal planner, and shopping list application** (`mealie/app.py:14`). It targets individuals and households who want to own their recipe data without depending on a commercial SaaS provider. The application is deployed as a single Docker container serving both a Nuxt 4 SPA frontend and a FastAPI backend (`mealie/main.py:7-19`).

## Top 3 Business Goals

| # | Goal | Evidence |
|---|---|---|
| 1 | **Recipe import from any website** — users paste a URL and get a structured recipe | `mealie/services/scraper/` uses `recipe-scrapers` + `extruct` to parse HTML from external sites (`mealie/services/scraper/scraper.py:25-50`) |
| 2 | **Multi-tenant household organization** — multiple households share one instance, each with private data | Group → Household hierarchy enforced at repository level (`mealie/repos/repository_factory.py:110-119`) |
| 3 | **Self-hosted, zero cloud dependency by default** — runs on SQLite with no external API keys required | SQLite is the default DB engine (`mealie/core/settings/settings.py:205`); OpenAI features are optional (`mealie/services/openai/openai.py:100`) |

## Top 3 Quality Attributes

| # | Attribute | Scenario |
|---|---|---|
| Q1 | **Deployability** | A user with Docker experience deploys Mealie from a single `docker-compose.yml` in under 5 minutes, including first-run migration and seed data (`mealie/db/init_db.py:30-40`) |
| Q2 | **Data portability** | A user exports all recipes, meal plans, and shopping lists as a backup archive and restores them on a fresh instance without data loss (`mealie/services/backups/`) |
| Q3 | **Extensibility of recipe sources** | A developer adds a new scraper strategy (e.g. video-based recipes via `yt-dlp`) by implementing a single strategy class, without modifying existing scrapers (`mealie/services/scraper/scraper_strategies.py`) |

## Stakeholders

| Stakeholder | Role | Key concern |
|---|---|---|
| **Self-hosters** | Primary users — deploy and use the application | Simple deployment, reliable data storage, recipe import quality |
| **Contributors** | Open-source developers submitting PRs | Clear architecture, fast feedback loops (`task py:check`, `task ui:check`), code generation workflow |
| **Instance administrators** | Manage multi-household deployments | User/group management, LDAP/OIDC integration (`mealie/core/security/providers/`), backup/restore |
