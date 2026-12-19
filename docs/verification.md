# Verification record

## Baseline: 2026-12-18

- Docker builds and four default services started successfully on Windows using Linux containers.
- Direct and proxied health checks returned `ok`; frontend returned HTTP 200.
- 12 backend tests passed, including a live PostgreSQL/Neo4j integration test.
- Frontend API test, lint, TypeScript check, and Vite build passed.
- A public `sindresorhus/p-limit` snapshot completed with 6 supported files, 50 nodes, and 78 edges; summary, module summary, impact, and smell endpoints responded.
- Summaries used the rule-based fallback. No live LLM verification or full benchmark run was performed in that baseline.

## Improvement pass: 2026-12-19

- 74 backend tests passed at 96.46% statement coverage with live PostgreSQL and Neo4j. Ruff and Black passed. Starlette emitted a TestClient deprecation warning.
- Frontend lint, type check, production build, one Vitest test, and seven Playwright workflows passed. The workflow tests cover controlled UI states with fixture API responses. Live captures use the running Compose app and real analysis data.
- Docker rebuilt both application images. The API applied source-commit migration `0002` to the existing database, and the health endpoint returned `ok`.
- Benchmark harness tests passed. Five of six real benchmark attempts completed across three repositories, with 91 supported files in the largest sample and a 29.656-second median among completed runs. One client timeout is retained. See [benchmark data](../benchmarks/results.md).
- Ollama started locally. The model download stalled and retried, so live model output is still pending. The public repository runs verify the rule-based fallback, and the provider contract tests verify model request and response handling with mocks.

GitHub Actions is configured. The results above are from local runs.
