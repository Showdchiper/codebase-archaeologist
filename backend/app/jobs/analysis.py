import logging
import tempfile
from pathlib import Path
from threading import BoundedSemaphore
from dataclasses import asdict
from app.core.config import settings
from app.graph.builder import build_graph
from app.graph.store import write_graph
from app.llm.cache import cached_summary
from app.models.db import Session, Repository, Smell, now
from app.parsers.python import parse_python
from app.parsers.javascript import parse_javascript
from app.services.clone import clone, sources, source_revision
from app.smells.detector import detect

log = logging.getLogger(__name__)
slots = BoundedSemaphore(settings.max_jobs)


def update(repo: str, **fields) -> None:
    with Session.begin() as db:
        row = db.get(Repository, repo)
        if row:
            for key, value in fields.items():
                setattr(row, key, value)
            row.updated_at = now()


def run_analysis(repo: str, url: str) -> None:
    """Run static analysis in a bounded background worker."""
    with slots:
        try:
            update(repo, status="running", stage="cloning", progress=10)
            with tempfile.TemporaryDirectory(prefix="arch-") as temp:
                root = Path(temp) / "repo"
                clone(url, root)
                files = sources(root)
                update(
                    repo,
                    stage="parsing",
                    progress=30,
                    file_count=len(files),
                    commit_sha=source_revision(root),
                )
                parsed = []
                for file in files:
                    path = file.relative_to(root).as_posix()
                    source = file.read_text(encoding="utf-8", errors="replace")
                    parsed.append(
                        (parse_python if file.suffix == ".py" else parse_javascript)(
                            path, source
                        )
                    )
                update(repo, stage="graph", progress=60)
                nodes, edges = build_graph(parsed)
                write_graph(repo, nodes, edges)
                findings = detect(nodes, edges)
                with Session.begin() as db:
                    db.add_all([Smell(repo_id=repo, **finding) for finding in findings])
                update(repo, stage="summarizing", progress=85)
                cached_summary(
                    repo,
                    "repo",
                    {
                        "nodes": [asdict(n) for n in nodes],
                        "edges": [asdict(e) for e in edges],
                    },
                )
            update(repo, status="completed", stage="completed", progress=100)
        except Exception as exc:
            log.error("analysis failed repo=%s type=%s", repo, type(exc).__name__)
            safe = (
                str(exc)
                if isinstance(exc, ValueError)
                and str(exc).startswith(
                    ("Repository", "Clone failed", "Use a public", "Invalid repository")
                )
                else "Analysis failed; inspect backend logs."
            )
            update(repo, status="failed", stage="failed", error=safe)
