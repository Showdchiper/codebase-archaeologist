# Product requirements — Codebase Archaeologist

## Problem and audience
Inherited repositories are expensive to understand: folder trees hide cross-module dependencies, documentation ages, and changing a widely used function can produce unexpected regressions. Provide a reproducible, evidence-linked map without requiring code execution or a paid subscription.

| Persona | Need | Outcome |
|---|---|---|
| New contributor | Understand unfamiliar code | Identify entry points and responsibilities |
| Maintainer | Plan a refactor | Find likely upstream dependents and cycles |
| Reviewer | Prioritize technical debt | Inspect actionable smell evidence |
| Student | Learn architecture | Explore real source relationships interactively |

## Goals and non-goals
- Ingest public GitHub repository snapshots for Python and JS/TS; show progress and recoverable failures.
- Store a navigable graph and explain architecture in plain language, with rule-based offline fallback.
- Return conservative, statically inferred impact evidence and configurable smell findings.
- Run locally using free software, optionally using free-tier remote inference.
- Non-goals: private repositories, runtime tracing, executing builds/tests of ingested projects, exact dynamic dispatch, vulnerability scanning, multi-tenant hosting, automatic refactoring, or guaranteed LLM correctness.

## Stories and acceptance criteria
| Story | Acceptance |
|---|---|
| Submit a URL | Valid canonical public HTTPS GitHub repository creates UUID and queued job; invalid host/path rejected; status reaches completed or failed. |
| Track analysis | Job exposes stage, percentage, error and timestamps; UI polls until terminal. |
| Explore graph | Graph shows typed nodes, edges and labels; search and node selection work; no cross-repository data. |
| Understand a repository | Repo and module summaries are cached; unavailable inference produces a clearly labeled deterministic summary. |
| Plan a change | Exact ID or unambiguous name returns reverse dependency paths up to 5 hops by default; minimum depth then fan-in ordering; ambiguous target returns conflict. |
| Inspect smells | Report includes kind, location, measured value and threshold where applicable; cycles list participating modules. |
| Run locally | Copy environment file and start Compose; stores persist through restart. |

## Functional requirements
Accept repository root URLs only. Clone shallowly without submodules or credentials, enforce time/file/byte limits and skip generated/vendor folders and symlinks. Parse supported sources with AST/tree-sitter, extract module/class/function definitions, imports and resolvable calls; record unresolved limitations. Persist metadata, summaries and findings in PostgreSQL; graph in Neo4j. Expose documented REST API and dashboard. Background task updates job state; failed jobs remain visible. Summary cache has provider/model and evidence provenance.

## Non-functional requirements and metrics
Targets (not measured): 95% successful analysis of eligible repositories under configured limits, 90% coverage on core static analysis routines and 80% overall backend coverage as an ongoing target, p95 status reads <500 ms on local stack, median time-to-first useful map <3 min for small repos, no source execution, no secrets in logs, all controls keyboard accessible. Track completed/failed jobs, files parsed, wall time, unresolved edges and usefulness feedback. Benchmark separately from production, report sample and configuration.

## Scope and risks
MVP: one snapshot per submission, local deployment, static syntax-based resolution, summaries, reverse graph traversal and smells. Future: incremental commits, additional languages, type-aware call graph, persistent queue, authentication, graph pagination, source-line navigation and richer telemetry.
Risks: dynamic imports/aliases create false negatives (label analysis approximate); huge/untrusted repositories exhaust resources (limits and temporary storage); LLM hallucinations/quotas (bounded evidence and fallback); interrupted in-process jobs (mark failed at restart); graph/SQL non-atomic writes (only expose completed analyses); provider data disclosure (local default and opt-in cloud).
