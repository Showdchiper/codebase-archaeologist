# Summary evidence and evaluation

The provider receives module, function, class and edge counts, plus bounded lists of module paths and symbol names. Source bodies are excluded. The UI displays provider and model. A summary is cached per snapshot and scope, so use a fresh snapshot when switching providers.

Compare generated text with the graph counts and paths. Flag invented behavior or unsupported claims. Timeout, retry, malformed response, and missing credential paths have automated tests. The deterministic fallback reports structural counts when inference is unavailable.

The local Ollama workflow uses `llama3.2:1b`. Cloud adapters were exercised with mocked responses. See [verification](verification.md) for live results.

The local service started, but its model download repeatedly slowed and retried. A successful live generation is pending. The benchmark snapshots provide observed fallback output.

After pulling the model and starting the app, run `python benchmarks/check_ollama.py` from the project root. It submits a fresh snapshot, captures the response and graph counts, and checks that the cached response and provider match.
