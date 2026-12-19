"""Measure real snapshots. Preserve failures and raw evidence; never rewrite claims."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
from statistics import mean, median
from time import perf_counter, sleep
from urllib.request import Request, urlopen

DEFAULT_REPOS = [
    "https://github.com/sindresorhus/p-limit",
    "https://github.com/psf/requests",
    "https://github.com/pallets/click",
]


def request(base: str, path: str, body: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    with urlopen(Request(base.rstrip("/") + path, data=data,
                         headers={"Content-Type": "application/json"}), timeout=30) as response:
        return json.load(response)


def benchmark(base: str, urls: list[str], timeout: float, repeats: int) -> list[dict]:
    results = []
    for repeat in range(1, repeats + 1):
        for url in urls:
            started = perf_counter()
            row = dict(repository=url, repeat=repeat, status="failed", snapshot_id=None,
                       commit_sha=None, files=None, nodes=None, edges=None, provider=None,
                       model=None, seconds=None, error=None)
            try:
                job = request(base, "/api/repos", {"github_url": url})
                row["snapshot_id"] = job["id"]
                while perf_counter() - started < timeout:
                    status = request(base, f"/api/repos/{job['id']}/status")
                    if status["status"] in {"completed", "failed"}:
                        row.update(status=status["status"], files=status["file_count"],
                                   commit_sha=status.get("commit_sha"), error=status.get("error"))
                        break
                    sleep(0.5)
                else:
                    row.update(status="timed out", error="Harness timeout; server job may still finish")
                # End-to-end analysis duration excludes subsequent evidence downloads.
                row["seconds"] = round(perf_counter() - started, 3)
                if row["status"] == "completed":
                    graph = request(base, f"/api/repos/{job['id']}/graph")
                    summary = request(base, f"/api/repos/{job['id']}/summary")
                    row.update(nodes=len(graph["nodes"]), edges=len(graph["edges"]),
                               provider=summary["provider"], model=summary["model"])
            except Exception as exc:
                row.update(status="error", error=type(exc).__name__)
            if row["seconds"] is None:
                row["seconds"] = round(perf_counter() - started, 3)
            results.append(row)
            print(json.dumps(row), flush=True)
    return results


def report(run: dict) -> str:
    rows = run["results"]
    completed = [row for row in rows if row["status"] == "completed"]
    lines = ["# Measured benchmark results", "", f"Run UTC: {run['started_at']}",
             f"Environment: {run['environment']}", "",
             "Sequential fresh snapshots; each sample includes network clone, parsing, graph/database writes, and summary. "
             "Polling adds up to approximately 0.5 seconds. No cloned repository code was executed. "
             "Repeated runs may benefit from OS/network caches; this is not a controlled cold-cache experiment.", "",
             "| Repository | Run | Status | Files | Nodes | Edges | Provider | Seconds |",
             "|---|---:|---|---:|---:|---:|---|---:|"]
    for row in rows:
        lines.append(f"| {row['repository']} | {row['repeat']} | {row['status']} | {row['files']} | {row['nodes']} | {row['edges']} | {row['provider']} | {row['seconds']:.3f} |")
    lines += ["", f"Completed: {len(completed)}/{len(rows)} attempts across {len({r['repository'] for r in rows})} repositories."]
    if completed:
        durations = [r["seconds"] for r in completed]
        lines += [f"Completed samples: mean {mean(durations):.3f}s; median {median(durations):.3f}s; range {min(durations):.3f}-{max(durations):.3f}s.",
                  f"Largest completed sample: {max(r['files'] for r in completed)} supported source files. This is not a maximum-capacity claim."]
    lines += ["", "## Reproduction and limits", "",
              "See results.json for source commit IDs, snapshot IDs, provider/model, timestamps, errors, and settings notes. "
              "The API currently analyzes the default branch tip; recorded commits identify this run but the submission API cannot pin a historical revision. "
              "Network and repository changes affect later runs. Do not infer general success rates or developer productivity from this small sample.", ""]
    for row in rows:
        if row["error"]:
            lines.append(f"- {row['repository']} run {row['repeat']}: {row['error']}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--environment", default="Not recorded; supply --environment for published measurements")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    parser.add_argument("repos", nargs="*", default=DEFAULT_REPOS)
    args = parser.parse_args()
    if args.repeat < 1 or args.timeout <= 0:
        parser.error("repeat and timeout must be positive")
    run = dict(started_at=datetime.now(timezone.utc).isoformat(), environment=args.environment,
               client_platform=platform.platform(), repeats=args.repeat, timeout=args.timeout,
               results=benchmark(args.base, args.repos, args.timeout, args.repeat))
    run["finished_at"] = datetime.now(timezone.utc).isoformat()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "results.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "results.md").write_text(report(run), encoding="utf-8")


if __name__ == "__main__":
    main()
