import hashlib
import json
from sqlalchemy.dialects.postgresql import insert
from app.llm.providers import summarize
from app.models.db import Session, Summary


def cached_summary(repo: str, scope: str, graph: dict) -> dict:
    with Session() as db:
        existing = db.get(Summary, (repo, scope))
        if existing:
            return result(existing)
    nodes = graph["nodes"]
    if scope != "repo":
        nodes = [n for n in nodes if n["path"] == scope]
    ids = {n["id"] for n in nodes}
    modules = sorted(
        (n for n in nodes if n["kind"] == "Module"),
        key=lambda n: -(n["fan_in"] + n["fan_out"]),
    )
    evidence = {
        "modules": len(modules),
        "functions": sum(n["kind"] == "Function" for n in nodes),
        "classes": sum(n["kind"] == "Class" for n in nodes),
        "dependencies": sum(
            e["kind"] != "DEFINES" and (e["source"] in ids or e["target"] in ids)
            for e in graph["edges"]
        ),
        "top_modules": [n["path"] for n in modules[:30]],
        "symbols": [n["name"] for n in nodes if n["kind"] != "Module"][:100],
    }
    fingerprint = hashlib.sha256(
        json.dumps(evidence, sort_keys=True).encode()
    ).hexdigest()
    text, provider, model = summarize(evidence)
    with Session.begin() as db:
        db.execute(
            insert(Summary)
            .values(
                repo_id=repo,
                scope=scope,
                text=text,
                provider=provider,
                model=model,
                evidence_hash=fingerprint,
            )
            .on_conflict_do_nothing()
        )
        return result(db.get(Summary, (repo, scope)))


def result(summary: Summary) -> dict:
    return {
        "text": summary.text,
        "provider": summary.provider,
        "model": summary.model,
        "evidence_hash": summary.evidence_hash,
    }
