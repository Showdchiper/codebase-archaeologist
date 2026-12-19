# Reliability and interview notes

PostgreSQL owns snapshot state, findings, and cached summaries. Neo4j stores dependencies and runs reverse traversal with repository scoping and a depth limit. A PostgreSQL-only design using recursive queries would simplify deployment. Neo4j makes traversal explicit while adding a second store to operate.

One API process runs background jobs with a concurrency limit. This keeps the local deployment simple. If the process restarts, queued and running jobs are marked failed on startup. Retry creates a fresh snapshot. The API serves results only after completion, so a graph committed before a later SQL failure stays hidden. If SQL itself is unavailable, the worker may be unable to persist the failed status until startup recovery. A future durable worker would need a persisted job queue, leases, idempotent writes, and reconciliation of orphaned graphs.
