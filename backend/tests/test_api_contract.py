"""Live-store contracts: isolation, cache, validation, and sanitized failures."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from neo4j.exceptions import ServiceUnavailable
from sqlalchemy import delete
from sqlalchemy.exc import SQLAlchemyError

from app.main import app
from app.api import routes
from app.graph.store import driver, write_graph
from app.llm import cache
from app.models.db import Session, Repository
from app.parsers.types import Node, Edge

pytestmark = pytest.mark.integration


@pytest.fixture
def snapshots():
    ids = [str(uuid4()), str(uuid4())]
    with Session.begin() as db:
        db.add_all(
            [
                Repository(
                    id=i,
                    github_url="https://github.com/example/example.git",
                    status="completed",
                    stage="completed",
                    progress=100,
                )
                for i in ids
            ]
        )
    try:
        yield ids
    finally:
        with driver.session() as graph:
            graph.run(
                "MATCH (n:CodeNode) WHERE n.repo_id IN $ids DETACH DELETE n", ids=ids
            ).consume()
        with Session.begin() as db:
            db.execute(delete(Repository).where(Repository.id.in_(ids)))


def test_validation_and_missing_repository():
    client = TestClient(app)
    assert (
        client.post(
            "/api/repos", json={"github_url": "https://example.com/a/b"}
        ).status_code
        == 400
    )
    assert client.post("/api/repos", json={"github_url": ""}).status_code == 422
    assert client.get("/api/repos/does-not-exist").status_code == 404
    assert (
        client.get(
            "/api/repos/nope/impact", params={"target": "x", "max_depth": 11}
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "endpoint",
    ["graph", "summary", "smells", "modules/a.py/summary", "impact?target=x"],
)
def test_unfinished_snapshots_are_hidden(snapshots, endpoint):
    with Session.begin() as db:
        db.get(Repository, snapshots[0]).status = "failed"
    assert (
        TestClient(app).get(f"/api/repos/{snapshots[0]}/{endpoint}").status_code == 409
    )


def test_impact_ambiguity_missing_target_and_isolation(snapshots):
    first, second = snapshots
    nodes = [
        Node("a.py", "a.py", "a.py", "Module"),
        Node("a.py::f:1", "f", "a.py", "Function"),
        Node("a.py::f:2", "f", "a.py", "Function"),
    ]
    write_graph(first, nodes, [Edge("a.py", "a.py::f:1", "CALLS")])
    write_graph(
        second,
        [
            Node("other.py", "other.py", "other.py", "Module"),
            Node("a.py::f:1", "f", "other.py", "Function"),
        ],
        [Edge("other.py", "a.py::f:1", "CALLS")],
    )
    client = TestClient(app)
    base = f"/api/repos/{first}"
    assert client.get(base + "/impact", params={"target": "f"}).status_code == 409
    assert client.get(base + "/impact", params={"target": "missing"}).status_code == 404
    assert client.get(base + "/modules/missing.py/summary").status_code == 404
    data = client.get(base + "/impact", params={"target": "a.py::f:1"}).json()
    assert [hit["id"] for hit in data["hits"]] == ["a.py"]
    graph = client.get(base + "/graph").json()
    assert {n["repo_id"] for n in graph["nodes"]} == {first}


def test_summary_cache_is_scoped_and_reused(snapshots, monkeypatch):
    calls = []

    def summarize(evidence):
        calls.append(evidence)
        return "Fixture summary", "test", "fixture-v1"

    monkeypatch.setattr(cache, "summarize", summarize)
    graph = {
        "nodes": [
            dict(
                id="a.py", path="a.py", kind="Module", name="a.py", fan_in=0, fan_out=0
            )
        ],
        "edges": [],
    }
    first = cache.cached_summary(snapshots[0], "repo", graph)
    assert cache.cached_summary(snapshots[0], "repo", graph) == first
    cache.cached_summary(snapshots[0], "a.py", graph)
    cache.cached_summary(snapshots[1], "repo", graph)
    assert len(calls) == 3
    assert len(first["evidence_hash"]) == 64


@pytest.mark.parametrize(
    "error",
    [ServiceUnavailable("private connection"), SQLAlchemyError("private database")],
)
def test_store_errors_are_sanitized(snapshots, monkeypatch, error):
    def fail(*args):
        raise error

    monkeypatch.setattr(routes, "graph", fail)
    response = TestClient(app).get(f"/api/repos/{snapshots[0]}/graph")
    assert response.status_code == 503
    assert response.json() == {"detail": "Data store unavailable"}
