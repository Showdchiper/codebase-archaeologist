from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from neo4j.exceptions import Neo4jError, ServiceUnavailable
from sqlalchemy import text, update
from sqlalchemy.exc import SQLAlchemyError
from app.api.routes import router
from app.graph.store import driver, initialize
from app.models.db import Session, Repository


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()
    with Session.begin() as db:
        db.execute(
            update(Repository)
            .where(Repository.status.in_(["running", "queued"]))
            .values(
                status="failed", stage="failed", error="Analysis interrupted by restart"
            )
        )
    yield
    driver.close()


app = FastAPI(title="Codebase Archaeologist", lifespan=lifespan)
app.include_router(router)


@app.exception_handler(SQLAlchemyError)
@app.exception_handler(Neo4jError)
@app.exception_handler(ServiceUnavailable)
async def database_error(request: Request, exc: Exception):
    return JSONResponse(status_code=503, content={"detail": "Data store unavailable"})


@app.get("/health")
def health():
    try:
        with Session() as db:
            db.execute(text("SELECT 1"))
        driver.verify_connectivity()
        return {"status": "ok"}
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
