# 3. Context and Scope

> arc42 chapter 3 — the system boundary: what is Mealie, what is not.

## System Context Diagram

```mermaid
graph TB
    subgraph "External Actors"
        User["Browser / Mobile User"]
        RecipeSites["Recipe Websites"]
        OpenAIAPI["OpenAI-compatible API"]
        SMTPServer["SMTP Server"]
        AuthProvider["LDAP / OIDC Provider"]
        AppriseTargets["Notification Targets<br/>(webhooks, push, email, etc.)"]
    end

    Mealie["Mealie<br/>(FastAPI + Nuxt SPA<br/>single container)"]

    User -->|"HTTPS"| Mealie
    Mealie -->|"HTTP GET (recipe-scrapers)"| RecipeSites
    Mealie -->|"HTTPS (OpenAI SDK)"| OpenAIAPI
    Mealie -->|"SMTP"| SMTPServer
    Mealie -->|"LDAP / OIDC"| AuthProvider
    Mealie -->|"HTTP (Apprise)"| AppriseTargets

    subgraph "Data Stores (inside container)"
        SQLite["SQLite (default)"]
        Postgres["PostgreSQL (optional)"]
        FS["Filesystem<br/>(images, backups)"]
    end

    Mealie --> SQLite
    Mealie --> Postgres
    Mealie --> FS
```

## External Interfaces

| Interface | Direction | Protocol | Purpose | Code reference |
|---|---|---|---|---|
| Browser / Mobile | inbound | HTTPS | SPA frontend served by Nuxt, API calls to `/api/*` | `mealie/routes/__init__.py:3` |
| Recipe websites | outbound | HTTP(S) | Scrape recipe HTML for structured import | `mealie/services/scraper/scraper.py:25-50` |
| OpenAI-compatible API | outbound | HTTPS | AI ingredient parsing, recipe-from-image, audio transcription | `mealie/services/openai/openai.py:100-259` |
| SMTP server | outbound | SMTP | Password reset, invitation emails | `mealie/services/email/email_service.py` |
| LDAP directory | outbound | LDAP(S) | User authentication against corporate directory | `mealie/core/security/providers/ldap_provider.py` |
| OIDC provider | outbound | HTTPS | SSO authentication via OpenID Connect | `mealie/core/security/providers/openid_provider.py` |
| Apprise targets | outbound | HTTP(S) | Event notifications (webhooks, push, Slack, etc.) via Apprise library | `mealie/services/event_bus_service/event_bus_listeners.py` |

## In-Scope / Out-of-Scope

| In scope | Out of scope |
|---|---|
| Recipe CRUD, import from URL, manual entry | Recipe authoring collaboration (no real-time co-editing) |
| Meal planning and shopping lists per household | Grocery delivery integration |
| Multi-tenant group/household data isolation | Per-field access control within a household |
| User management: local credentials, LDAP, OIDC | User federation across Mealie instances |
| Backup/restore of all user data | Incremental or continuous replication to external systems |
| Optional AI features (ingredient parsing, image recognition) | Training or fine-tuning ML models |
| SQLite (default) and PostgreSQL support | Other database engines (MySQL, MongoDB, etc.) |
| Single-container deployment via Docker | Kubernetes-native or multi-container microservice deployment |
