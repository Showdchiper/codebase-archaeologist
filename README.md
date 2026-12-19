# Codebase Archaeologist

Codebase Archaeologist maps dependencies in public GitHub repositories without running their code. It supports Python, JavaScript, and TypeScript. Use the graph to explore an unfamiliar codebase, check which files depend on a function or module, and find import cycles or other code smells.

![Dependency graph for p-limit](docs/media/graph.png)

[Overview screenshot](docs/media/overview.png) · [Impact results](docs/media/impact.png) · [Walkthrough](docs/demo.md)

## Run locally

Start Docker Desktop with Linux containers (or Docker Engine with Compose). Docker installs the application runtimes, Git, and databases inside containers. No host Python, Node, API key, or separate database installation is required for this path.

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

In PowerShell, use `Copy-Item .env.example .env` for the first command. Copy only on first setup; retain existing settings on subsequent runs.

- App: **http://localhost:5173**
- API reference: http://localhost:8000/docs
- Health: http://localhost:8000/health

Try `https://github.com/sindresorhus/p-limit`. After analysis finishes, open **Graph**, select `index.js`, and choose **Analyze impact** to see which files depend on it. The first build downloads images and dependencies. The API applies database migrations at startup.

```bash
docker compose logs --tail 100
docker compose stop                 # keep containers and database volumes
docker compose up -d               # start again
```

If a Windows terminal opened before Docker installation cannot find `docker` or `docker-credential-desktop`, restart the terminal/IDE. For the per-user Docker Desktop installation, the current terminal can also be repaired with:

```powershell
$env:PATH = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin;" + $env:PATH
docker compose up --build -d
```

## Architecture

```mermaid
flowchart LR
    UI[React dashboard] --> API[FastAPI]
    API --> SQL[(PostgreSQL: jobs, findings, summaries)]
    API --> JOB[In-process background job]
    JOB --> CLONE[Bounded shallow Git clone]
    CLONE --> PARSE[Python AST / tree-sitter JS and TS]
    PARSE --> GRAPH[Static resolver and smell detector]
    GRAPH --> NEO[(Neo4j dependency graph)]
    GRAPH --> SQL
    GRAPH --> SUMMARY[Evidence-based summary]
    SUMMARY --> LOCAL[Rule-based fallback / optional Ollama]
    API --> NEO
```

FastAPI handles requests and runs analysis jobs. PostgreSQL stores job status and summaries, while Neo4j stores the dependency graph and finds upstream references. React renders the results. See [architecture](docs/architecture.md) and [design decisions](docs/decisions.md).

## Capabilities and boundaries

| Capability | Contract |
|---|---|
| Languages | Python, JavaScript, JSX, TypeScript, TSX, MJS, CJS |
| Graph | Modules, functions, classes; containment, imports, selected calls |
| Impact | Reverse graph reachability, ranked by minimum depth then fan-in; not runtime proof |
| Smells | Large functions, deep nesting, highly connected modules, import cycles |
| Summaries | Bounded structural metadata; source bodies are not sent to providers |
| Input | Public GitHub root URLs only; no private repositories or arbitrary hosts |
| Isolation | Source is parsed, never imported, built, tested, or executed |

Default limits: 100 MB clone, 3,000 supported files, 500 KB per source file, 90-second clone timeout, two concurrent jobs. Oversized individual files and vendor/generated directories are skipped. See `.env.example` and [accuracy limitations](docs/accuracy.md).

## Optional local AI

```bash
docker compose --profile llm up -d
docker compose exec ollama ollama pull llama3.2:1b
```

Model downloads need additional disk and memory. Existing summary caches retain their original provider; submit a new snapshot to compare model-backed output. Optional Groq/Gemini require explicit provider selection and your own credentials; do not assume free quota. See [AI evidence and evaluation](docs/ai-evaluation.md).

## Develop and verify

```bash
cd backend
python -m pip install -e '.[dev]'
python -m pytest -m 'not integration'
ruff check .
black --check .
cd ../frontend
npm ci
npm test
npm run lint
npm run build
npx playwright install chromium
npm run test:e2e
```

Use `npm.cmd` in PowerShell if `npm.ps1` is blocked. The backend clone worker targets Linux; run full integration in containers or Linux. Hosted CI provisions both databases, runs migrations and tests, and smoke-tests Compose. A workflow file is not evidence of a successful hosted run: see [verification records](docs/verification.md).

With the app running and its database migrated, run the backend suite from the project root:

```bash
docker compose -f docker-compose.yml -f compose.test.yml build tests
docker compose -f docker-compose.yml -f compose.test.yml run --rm tests
```

## Results and limits

Local verification passed 74 backend tests at 96.46% statement coverage, one frontend unit test, and seven browser workflow tests. Five of six benchmark attempts completed across three public repositories. The largest completed sample contained 91 supported files. See [verification](docs/verification.md) and [benchmark results](benchmarks/results.md) for the environment and timeout.

This is a single-user workstation application. Ports bind to loopback; there is no public authentication. Native parsing is not a hardened hostile-code sandbox. Interrupted jobs cannot resume; they are marked failed at API startup. Do not run multiple API workers or expose the app publicly without redesigning job ownership and access control.
