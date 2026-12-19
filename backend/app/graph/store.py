from dataclasses import asdict
from neo4j import GraphDatabase, Query
from app.core.config import settings
from app.parsers.types import Edge, Node

driver = GraphDatabase.driver(
    settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
)


def initialize() -> None:
    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT code_id IF NOT EXISTS FOR (n:CodeNode) REQUIRE (n.repo_id,n.id) IS UNIQUE"
        ).consume()
        session.run(
            "CREATE INDEX code_name IF NOT EXISTS FOR (n:CodeNode) ON (n.repo_id,n.name)"
        ).consume()


def write_graph(repo: str, nodes: list[Node], edges: list[Edge]) -> None:
    def write(tx):
        tx.run(
            "MATCH (n:CodeNode {repo_id:$repo}) DETACH DELETE n", repo=repo
        ).consume()
        for label in ("Module", "Function", "Class"):
            rows = [asdict(n) for n in nodes if n.kind == label]
            for i in range(0, len(rows), 500):
                tx.run(
                    f"UNWIND $rows AS row CREATE (n:CodeNode:{label}) SET n=row,n.repo_id=$repo",
                    rows=rows[i : i + 500],
                    repo=repo,
                ).consume()
        for kind in ("DEFINES", "IMPORTS", "CALLS"):
            rows = [asdict(e) for e in edges if e.kind == kind]
            for i in range(0, len(rows), 500):
                tx.run(
                    f"""UNWIND $rows AS row
                MATCH (a:CodeNode {{repo_id:$repo,id:row.source}}),(b:CodeNode {{repo_id:$repo,id:row.target}})
                MERGE (a)-[:{kind}]->(b)""",
                    rows=rows[i : i + 500],
                    repo=repo,
                ).consume()

    with driver.session() as session:
        session.execute_write(write)


def graph(repo: str) -> dict:
    with driver.session() as session:
        nodes = [
            dict(r["n"])
            for r in session.run(
                "MATCH (n:CodeNode {repo_id:$repo}) RETURN n ORDER BY n.id", repo=repo
            )
        ]
        edges = [
            dict(r)
            for r in session.run(
                """MATCH (a:CodeNode {repo_id:$repo})-[r]->(b:CodeNode {repo_id:$repo})
          RETURN a.id AS source,b.id AS target,type(r) AS kind ORDER BY source,target,kind""",
                repo=repo,
            )
        ]
    return {"nodes": nodes, "edges": edges}


def impact_query(depth: int) -> str:
    if type(depth) is not int or not 1 <= depth <= 10:
        raise ValueError("Depth must be between 1 and 10")
    return f"""MATCH (t:CodeNode {{repo_id:$repo,id:$target}})
    MATCH p=(a:CodeNode)-[:IMPORTS|CALLS|DEFINES*1..{depth}]->(t)
    WHERE a <> t AND all(n IN nodes(p) WHERE n.repo_id=$repo)
    WITH a,min(length(p)) AS depth
    RETURN a.id AS id,a.name AS name,a.path AS path,a.kind AS kind,depth,a.fan_in AS fan_in
    ORDER BY depth ASC,fan_in DESC,id ASC LIMIT 5000"""


def impact(repo: str, target: str, depth: int) -> dict:
    with driver.session() as session:
        exact = session.run(
            "MATCH (n:CodeNode {repo_id:$repo,id:$target}) RETURN n.id AS id",
            repo=repo,
            target=target,
        ).single()
        if exact:
            resolved = exact["id"]
        else:
            matches = list(
                session.run(
                    "MATCH (n:CodeNode {repo_id:$repo,name:$target}) RETURN n.id AS id LIMIT 2",
                    repo=repo,
                    target=target,
                )
            )
            if not matches:
                raise KeyError("Target not found")
            if len(matches) > 1:
                raise ValueError("Ambiguous target; use exact node ID")
            resolved = matches[0]["id"]
        hits = [
            dict(r)
            for r in session.run(
                Query(impact_query(depth), timeout=20), repo=repo, target=resolved
            )
        ]
    return {
        "target": resolved,
        "hits": hits,
        "modules": [h for h in hits if h["kind"] == "Module"],
    }
