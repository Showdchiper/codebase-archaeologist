"""Run after alembic upgrade head with PostgreSQL and Neo4j available."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from app.main import app
from app.jobs import analysis
from app.llm.providers import HTTPProvider
from app.models.db import Session, Repository
from app.graph.store import driver

pytestmark = pytest.mark.integration


def test_full_api_pipeline(monkeypatch):
    def fixture_clone(url, dest):
        dest.mkdir()
        (dest / "a.py").write_text("from b import g\ndef f():\n    g()")
        (dest / "b.py").write_text("def g():\n    pass")

    def offline(self, prompt):
        raise ValueError("offline fixture")

    monkeypatch.setattr(analysis, "clone", fixture_clone)
    monkeypatch.setattr(HTTPProvider, "generate", offline)
    with TestClient(app) as client:
        created = client.post(
            "/api/repos", json={"github_url": "https://github.com/example/example"}
        )
        assert created.status_code == 202
        repo = created.json()["id"]
        try:
            assert (
                client.get(f"/api/repos/{repo}/status").json()["status"] == "completed"
            )
            graph = client.get(f"/api/repos/{repo}/graph").json()
            assert len(graph["nodes"]) == 4
            hits = client.get(
                f"/api/repos/{repo}/impact", params={"target": "g", "max_depth": 5}
            ).json()["hits"]
            assert any(h["name"] == "f" and h["depth"] == 1 for h in hits)
            assert len({h["id"] for h in hits}) == len(hits)
            assert [h["depth"] for h in hits] == sorted(h["depth"] for h in hits)
            assert (
                client.get(f"/api/repos/{repo}/summary").json()["provider"]
                == "rule-based"
            )
            assert (
                client.get(f"/api/repos/{repo}/modules/a.py/summary").status_code == 200
            )
            assert client.get(f"/api/repos/{repo}/smells").status_code == 200
            assert client.get("/health").status_code == 200
        finally:
            with driver.session() as session:
                session.run(
                    "MATCH (n:CodeNode {repo_id:$repo}) DETACH DELETE n", repo=repo
                ).consume()
            with Session.begin() as db:
                db.execute(delete(Repository).where(Repository.id == repo))
