---
status: accepted
date: 2026-05-08
decision-makers: [CAS-AISE course participants]
consulted: []
informed: [future contributors]
---

# Record architecture decisions using MADR v4

## Context and Problem Statement

The Mealie codebase contains several significant architectural choices — class-based views via a custom `@controller` decorator (`mealie/routes/_base/controller.py:20`), a god-factory `AllRepositories` with ~30 cached properties (`mealie/repos/repository_factory.py:102`), bidirectional coupling between `mealie/schema/` and `mealie/db/`, and dual ingredient-parsing paths — but none of these choices are formally documented. Future contributors cannot reconstruct *why* a particular structural approach was chosen, which alternatives were considered, or under what constraints the decision was made. This leads to inconsistent evolution of the architecture and repeated discussions about settled questions.

## Decision Drivers

* Contributors need to understand the rationale behind structural choices before proposing changes
* Architectural knowledge currently exists only in the heads of original authors and scattered code comments
* The project has identified at least 6 layering violations (see `SYSTEM_OVERVIEW.md`, Legacy Assessment) whose resolution requires understanding original design intent
* The CAS-AISE software architecture course requires traceable architecture decisions

## Considered Options

* No records — continue without formal decision documentation
* Prose in CONTRIBUTING.md — add a "Design Rationale" section to the existing contributor guide
* MADR v4 ADRs in `docs/decisions/` — one file per decision, canonical template, immutable once accepted

## Decision Outcome

Chosen option: "MADR v4 ADRs in `docs/decisions/`", because it provides a standardized, searchable, tool-parseable format that scales with the number of decisions. Each ADR is immutable once accepted, preserving the context at the time of the decision. The MADR v4 template enforces structured thinking (drivers, alternatives, consequences, confirmation) that prose sections do not.

### Consequences

* Good, because every architectural choice has a permanent, citable record with its context and alternatives
* Good, because the standardized format (MADR v4) is widely adopted and supported by tooling (e.g., adr-tools, Log4brains)
* Good, because immutability prevents retroactive rationalization — new information produces a new ADR that supersedes the old one
* Bad, because writing an ADR adds overhead to PRs that introduce structural changes
* Bad, because ADRs can become orphaned if the code they describe is refactored without updating the index

### Confirmation

Reviewers reject any PR that introduces an architectural change (new package, new external dependency, new cross-cutting pattern, changed layering) without an accompanying ADR in `docs/decisions/`. CI lints `docs/decisions/` for the three required MADR v4 headings (`Context and Problem Statement`, `Considered Options`, `Decision Outcome`) and a `### Confirmation` sub-section.

## Pros and Cons of the Options

### No records

Status quo — architectural knowledge stays informal.

* Good, because zero overhead on contributors
* Bad, because rationale is lost when original authors leave the project
* Bad, because the same design discussions recur without resolution
* Bad, because layering violations accumulate without a documented baseline to judge against

### Prose in CONTRIBUTING.md

Add a "Design Rationale" section to the contributor guide explaining key choices in narrative form.

* Good, because low barrier — one file, familiar format
* Good, because discoverable — contributors already read CONTRIBUTING.md
* Neutral, because no enforced structure — quality depends on the writer
* Bad, because a single file becomes unwieldy as decisions accumulate
* Bad, because prose is mutable — edits can silently revise history, losing the original context
* Bad, because not individually addressable — cannot link to or supersede a specific decision

### MADR v4 ADRs in `docs/decisions/`

One Markdown file per decision, following the MADR v4 template with frontmatter metadata.

* Good, because each decision is individually addressable, linkable, and supersedable
* Good, because the template enforces drivers, alternatives, consequences, and confirmation — preventing shallow records
* Good, because immutable-once-accepted preserves decision context at the point in time it was made
* Neutral, because requires contributors to learn the MADR template (mitigated by the `document-decision` skill)
* Bad, because adds process overhead — every structural PR needs an accompanying ADR file

## More Information

* MADR v4 specification: https://adr.github.io/madr/
* Template source: https://github.com/adr/madr/blob/develop/template/adr-template.md
* This ADR follows the convention established by Michael Nygard's original ADR blog post, where ADR-0000 or ADR-0001 records the decision to use ADRs themselves
* The `document-decision` skill (`.agents/skills/document-decision/SKILL.md`) automates ADR creation following this template
* ADRs referenced from arc42 chapter 9 (`docs/arc42/09-architecture-decisions.md`)
