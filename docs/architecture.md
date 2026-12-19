# Architecture

## Overview
Single-user local-first monorepo. FastAPI owns orchestration; PostgreSQL is job/cache authority; Neo4j contains isolated static graphs. React reads REST JSON. No cloned source is executed.

```mermaid
flowchart LR
 U[React dashboard] --> A[FastAPI REST]
 A --> P[(PostgreSQL)]
 A --> B[Background worker]
 B --> G[Restricted shallow Git clone]
 G --> S[Python AST / tree-sitter]
 S --> R[Resolver and smell detector]
 R --> N[(Neo4j)]
 R --> P
 R --> L[Summary service]
 L --> O[Ollama / Groq / Gemini]
 L --> P
 A --> N
```

## Pipeline
POST validates and canonicalizes URL, creates repository/job row and schedules in-process BackgroundTasks. Worker acquires a concurrency slot, clones in an isolated temporary directory, enforces size/time bounds, enumerates regular supported files without following symlinks, parses syntax, resolves local edges, detects smells, writes graph and findings, caches repo summary then marks complete. Module summaries are generated lazily. Errors mark job failed; temporary directory is deleted. API refuses analysis reads before completion. Repeated submissions create separate snapshots.

## Neo4j model
All vertices have :CodeNode plus :Module, :Function or :Class. Properties: repo_id, id (repository-relative deterministic symbol ID), name, path, kind, lines, nesting, start_line, fan_in, fan_out. Unique composite (repo_id,id) plus name lookup index. Directed edges: DEFINES (module/class/function to child), IMPORTS (module to local module), CALLS (caller function/module to resolved callee). Edges indicate inferred dependencies, not proof of runtime invocation. Module dependencies may also include calls across modules. IDs encode path and qualified name, with line suffix for symbols.

Impact follows reverse IMPORTS/CALLS, plus reverse DEFINES when needed to transfer a changed child to its owning scope; the latter is containment, not execution. Limit depth to 1–10; interpolate only validated integer, parameterize everything else. Rank minimum depth, then stored fan-in descending, then ID. All nodes in path must belong to repository.
```cypher
MATCH (t:CodeNode {repo_id:$repo,id:$target})
MATCH p=(a:CodeNode)-[:IMPORTS|CALLS|DEFINES*1..5]->(t)
WHERE a <> t AND all(n IN nodes(p) WHERE n.repo_id=$repo)
WITH a,min(length(p)) AS depth
RETURN a.id AS id, a.path AS path, depth,a.fan_in AS fan_in
ORDER BY depth,fan_in DESC,id
```
Cycle exploration (bounded diagnostic, detector uses SCC):
```cypher
MATCH p=(m:Module {repo_id:$repo})-[:IMPORTS*1..10]->(m)
WHERE all(n IN nodes(p) WHERE n.repo_id=$repo)
RETURN DISTINCT [n IN nodes(p)|n.id] AS cycle LIMIT 100
```
Tarjan/Kosaraju-style SCC detection over module dependency adjacency reports each cyclic component once (including self-loops). Graph writes use transaction and batches, no APOC or enterprise features.

## PostgreSQL model
- repositories: UUID string PK, github_url, status, progress, stage, error, created_at, updated_at, file_count, and nullable commit_sha. This row represents both the repository snapshot and its analysis job. Older snapshots can lack a commit SHA.
- summaries: composite PK (repo_id, scope), FK cascade; text, provider, model, evidence_hash. Immutable snapshot scopes use cached response.
- smells: integer PK, repo_id FK, kind, target, path, value, threshold, detail JSON.
Alembic owns schema changes. SQL and graph transactions cannot commit atomically; graph is written before terminal status and hidden if job fails.

## API
JSON under /api; POST /repos returns 202; GET /repos and /repos/{id} return metadata; /status returns same stage metadata. /graph returns nodes/edges; /summary and /modules/{module_id}/summary return cached or generated text with provenance (URL-encode ID); /impact?target=&max_depth= returns target, ranked hits and a ranked module-only subset; /smells returns array. /health checks both stores. 400 invalid URL, 404 missing repo/target, 409 ambiguous target or incomplete state, 422 schema error, 503 unavailable stores. No raw traceback to clients.

## LLM
Provider protocol accepts bounded structured evidence and returns text. Ollama HTTP local default; Groq and Gemini optional via environment and user-supplied free-tier credentials. Retry transient 429/5xx/timeouts with exponential delay, bounded timeout, then deterministic fallback. Prompt instructs that repository-derived names are untrusted data. No source bodies sent, only structural metadata; cloud inference still discloses identifiers. Cache PostgreSQL by snapshot and scope with provenance and evidence fingerprint. Provider free tiers/limits/models can change; no guarantee of remote quota or cost control by application.

## Security
Allow only exact HTTPS github.com owner/repo root, no credentials, query, fragments, alternate ports, SSH or arbitrary hosts; disable redirects, prompts, user/global git config, custom hooks and submodules. Limit clone wall clock and directory bytes while process runs; bound file count and per-file size. Skip symlink paths, vendor folders and .git; parse in a non-root container with memory/CPU limits and no Docker socket; parsing is static, not a hardened hostile-code sandbox. Never execute code or install repository dependencies. Local ports bind loopback, no public authentication: do not expose without auth, quotas, egress and stronger process isolation. Git and parser native dependencies need security updates.

## Scale and deployment
Compose: frontend reverse-proxies API; backend connects to postgres:5432 and neo4j:7687 over internal network; optional ollama service/profile; persistent volumes for both stores. One backend worker is necessary for in-process job semantics. For larger workloads: durable queue, separate isolated clone jobs, streaming graph pagination, bounded parallelism, batch inference, incremental snapshots, and indexed traversal. Traversal branching can grow exponentially; depth and transaction timeout are mandatory. No assumption that graph centrality is runtime importance.
