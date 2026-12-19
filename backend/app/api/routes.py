from uuid import uuid4
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from sqlalchemy import select
from app.models.db import Repository, Session, Smell
from app.schemas.repo import RepoCreate, RepoRead
from app.services.clone import canonical_url
from app.jobs.analysis import run_analysis
from app.graph.store import graph, impact
from app.llm.cache import cached_summary

router = APIRouter(prefix="/api")


def repo_row(repo_id: str, ready: bool = False) -> RepoRead:
    with Session() as db:
        row = db.get(Repository, repo_id)
        if not row:
            raise HTTPException(404, "Repository not found")
        if ready and row.status != "completed":
            raise HTTPException(409, "Analysis not completed")
        return RepoRead.model_validate(row)


@router.post("/repos", status_code=202, response_model=RepoRead)
def create(payload: RepoCreate, tasks: BackgroundTasks):
    try:
        url = canonical_url(payload.github_url)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    with Session.begin() as db:
        row = Repository(id=str(uuid4()), github_url=url)
        db.add(row)
        db.flush()
        result = RepoRead.model_validate(row)
    tasks.add_task(run_analysis, result.id, url)
    return result


@router.get("/repos", response_model=list[RepoRead])
def list_repos():
    with Session() as db:
        return [
            RepoRead.model_validate(r)
            for r in db.scalars(
                select(Repository).order_by(Repository.created_at.desc()).limit(200)
            )
        ]


@router.get("/repos/{repo_id}", response_model=RepoRead)
@router.get("/repos/{repo_id}/status", response_model=RepoRead)
def details(repo_id: str):
    return repo_row(repo_id)


@router.get("/repos/{repo_id}/graph")
def get_graph(repo_id: str):
    repo_row(repo_id, True)
    return graph(repo_id)


@router.get("/repos/{repo_id}/summary")
def summary(repo_id: str):
    repo_row(repo_id, True)
    return cached_summary(repo_id, "repo", graph(repo_id))


@router.get("/repos/{repo_id}/modules/{module_id:path}/summary")
def module_summary(repo_id: str, module_id: str):
    repo_row(repo_id, True)
    data = graph(repo_id)
    if not any(n["id"] == module_id and n["kind"] == "Module" for n in data["nodes"]):
        raise HTTPException(404, "Module not found")
    return cached_summary(repo_id, module_id, data)


@router.get("/repos/{repo_id}/impact")
def get_impact(
    repo_id: str,
    target: str = Query(min_length=1, max_length=1024),
    max_depth: int = Query(5, ge=1, le=10),
):
    repo_row(repo_id, True)
    try:
        return impact(repo_id, target, max_depth)
    except KeyError as exc:
        raise HTTPException(404, "Target not found") from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/repos/{repo_id}/smells")
def smells(repo_id: str):
    repo_row(repo_id, True)
    with Session() as db:
        return [
            {
                k: getattr(r, k)
                for k in ("kind", "target", "path", "value", "threshold", "detail")
            }
            for r in db.scalars(
                select(Smell)
                .where(Smell.repo_id == repo_id)
                .order_by(Smell.kind, Smell.id)
            )
        ]
