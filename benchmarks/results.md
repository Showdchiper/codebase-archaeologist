# Measured benchmark results

Run UTC: 2026-12-19T05:14:47.256639+00:00
Environment: Windows host; Docker Desktop Linux containers; backend limit 2 CPUs/1 GiB; Neo4j heap 512 MiB/page cache 256 MiB; max_files 3000; max_repo_bytes 100000000; clone_timeout 90s; Ollama absent with rule-based fallback, llm_timeout 20s; sequential fresh snapshots

Sequential fresh snapshots; each sample includes network clone, parsing, graph/database writes, and summary. Polling adds up to approximately 0.5 seconds. No cloned repository code was executed. Repeated runs may benefit from OS/network caches; this is not a controlled cold-cache experiment.

| Repository | Run | Status | Files | Nodes | Edges | Provider | Seconds |
|---|---:|---|---:|---:|---:|---|---:|
| https://github.com/sindresorhus/p-limit | 1 | completed | 6 | 41 | 50 | rule-based | 27.187 |
| https://github.com/psf/requests | 1 | completed | 37 | 844 | 1111 | rule-based | 27.047 |
| https://github.com/pallets/click | 1 | completed | 91 | 2198 | 2541 | rule-based | 37.437 |
| https://github.com/sindresorhus/p-limit | 2 | completed | 6 | 41 | 50 | rule-based | 29.656 |
| https://github.com/psf/requests | 2 | completed | 37 | 844 | 1111 | rule-based | 42.516 |
| https://github.com/pallets/click | 2 | error | — | — | — | — | — |

Completed: 5/6 attempts across 3 repositories.
Completed samples: mean 32.769s; median 29.656s; range 27.047-42.516s.
Largest completed sample: 91 supported source files. This is not a maximum-capacity claim.

## Reproduction and limits

See results.json for source commit IDs, snapshot IDs, provider/model, timestamps, errors, and settings notes. The API currently analyzes the default branch tip; recorded commits identify this run but the submission API cannot pin a historical revision. Network and repository changes affect later runs. Do not infer general success rates or developer productivity from this small sample.

- The second Click attempt ended with a client timeout. Its raw elapsed time of 16,717 seconds exceeded the configured 300-second run budget and is unsuitable as an analysis timing. The raw record is preserved and all latency statistics use completed samples only.
