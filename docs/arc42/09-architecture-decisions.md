# 9. Architecture Decisions

> arc42 chapter 9 — index of Architecture Decision Records.
>
> Each ADR is an immutable record stored in `docs/decisions/`. This chapter serves as a pointer and summary index. Use the `document-decision` skill to create new ADRs.

## ADR Index

| # | Title | Status | Date | Summary |
|---|---|---|---|---|
| [0000](../decisions/0000-record-architecture-decisions.md) | Record architecture decisions using MADR v4 | accepted | 2026-05-08 | Adopt MADR v4 ADRs in `docs/decisions/` for all structural changes |

Full index with creation instructions: [`docs/decisions/README.md`](../decisions/README.md)

## How to Add a Decision

1. Create a new file in `docs/decisions/` following the naming convention `NNNN-title.md` (e.g. `0001-use-fastapi-cbv-pattern.md`).
2. Use the [document-decision skill](../../.agents/skills/document-decision/) or the MADR v4 template (see ADR-0000).
3. Add a row to the index table above and to [`docs/decisions/README.md`](../decisions/README.md).
4. If the decision is load-bearing (affects multiple packages), also add a one-line summary to [chapter 4 (Solution Strategy)](04-solution-strategy.md) when that chapter exists.

## Candidate Decisions (not yet recorded)

The following architectural choices were observed in the codebase but have no formal ADR. They are candidates for documentation:

1. **Class-based views via `@controller` decorator** — non-standard FastAPI pattern adapted from `fastapi-utils` (`mealie/routes/_base/controller.py:20-34`). Acknowledged as a "hack" at line 162.
2. **`AllRepositories` god-factory** — single factory with ~30 `cached_property` accessors (`mealie/repos/repository_factory.py:102-385`). Every new entity type requires editing this file.
3. **Schema ↔ DB bidirectional coupling** — Pydantic schemas import SQLAlchemy models for ORM config, creating a circular dependency between `mealie/schema/` and `mealie/db/`.
4. **Dual ingredient-parsing paths** — local NLP (`ingredient-parser-nlp`) and OpenAI-based parsing coexist without a unified interface.
5. **SQLite as default, PostgreSQL as optional** — architectural choice to support both engines, requiring SQL dialect awareness in migrations (`mealie/alembic/`).
