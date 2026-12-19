"""Submit a fresh public repository and save local model verification evidence."""

from datetime import datetime, timezone
import json
from pathlib import Path
from time import perf_counter, sleep

from benchmark import request

BASE = "http://localhost:8000"
REPO = "https://github.com/sindresorhus/p-limit"


def main() -> None:
    job = request(BASE, "/api/repos", {"github_url": REPO})
    endpoint = f"/api/repos/{job['id']}"
    deadline = perf_counter() + 150
    while perf_counter() < deadline:
        status = request(BASE, endpoint + "/status")
        if status["status"] == "failed":
            raise SystemExit(status["error"])
        if status["status"] == "completed":
            break
        sleep(0.5)
    else:
        raise SystemExit(f"Analysis timed out: {job['id']}")

    graph = request(BASE, endpoint + "/graph")
    summary = request(BASE, endpoint + "/summary")
    evidence = {
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository": REPO,
        "snapshot_id": job["id"],
        "commit_sha": status["commit_sha"],
        "files": status["file_count"],
        "nodes": len(graph["nodes"]),
        "edges": len(graph["edges"]),
        "node_types": {
            kind: sum(node["kind"] == kind for node in graph["nodes"])
            for kind in ("Module", "Function", "Class")
        },
        "dependency_edges": sum(edge["kind"] != "DEFINES" for edge in graph["edges"]),
        "summary": summary,
        "cache_match": summary == request(BASE, endpoint + "/summary"),
    }
    output = Path(__file__).resolve().parents[1] / "docs" / "ollama-result.json"
    output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    if summary["provider"] != "ollama" or not evidence["cache_match"]:
        raise SystemExit("Expected an Ollama summary and a matching cached response")


if __name__ == "__main__":
    main()
