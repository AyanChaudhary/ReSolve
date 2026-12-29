import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import PostgresDsn, SecretStr
from pydantic_settings import BaseSettings
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from . import account, identity, intelligence, routes, security


class Settings(BaseSettings):
    dsa_api_database_url: SecretStr


@asynccontextmanager
async def lifespan(app: FastAPI):
    url = Settings().dsa_api_database_url.get_secret_value()
    if PostgresDsn(url).scheme != "postgresql+psycopg":
        raise ValueError("Expected a PostgreSQL psycopg DSN")
    identity.configure()
    # Keep executor slots free for work using checked-out connections.
    app.state.admission = asyncio.Semaphore(12)
    engine = security.pool("API", 8)
    app.state.identity = security.pool("IDENTITY", 3)
    app.state.receipts = security.pool("DELETION", 2)
    app.state.engine = engine
    app.state.personal_jobs = None
    if os.getenv("APP_ENV") == "personal" and os.getenv("PERSONAL_JOBS_ENABLED") == "true":
        from .personal_jobs import PersonalJobs
        app.state.personal_jobs = PersonalJobs()
    try:
        yield
    finally:
        if app.state.personal_jobs:
            app.state.personal_jobs.close()
        engine.dispose()
        app.state.identity.dispose()
        app.state.receipts.dispose()


app = FastAPI(lifespan=lifespan, openapi_url=None, redirect_slashes=False)
app.middleware("http")(security.guard)
app.include_router(identity.router)
app.include_router(account.router)
app.include_router(routes.router)
app.include_router(intelligence.router)


@app.post("/api/v1/internal/jobs/run", status_code=202)
def run_personal_jobs():
    # The normal middleware requires the server-side gateway secret.
    # This path is deliberately absent from the public frontend route list.
    runner = app.state.personal_jobs
    if not runner:
        return JSONResponse({"status": "disabled"}, status_code=503)
    runner.request(immediate=True)
    return {"status": "queued"}


@app.exception_handler(RequestValidationError)
async def invalid(r, exc):
    return security.problem(r, 422, "VALIDATION_ERROR")


@app.exception_handler(HTTPException)
async def error(r, exc):
    return security.problem(r, exc.status_code, "HTTP_ERROR")


def health(available: bool) -> JSONResponse:
    return JSONResponse(
        {"status": "ok" if available else "unavailable"},
        status_code=200 if available else 503,
        headers={"Cache-Control": "no-store"},
    )


@app.get("/health/live")
async def live():
    return health(True)


@app.get("/health/ready")
def ready():
    try:
        for isolated in (app.state.identity, app.state.receipts):
            with isolated.connect() as connection:
                connection.execute(text("SELECT 1"))
        with app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            revision = connection.execute(
                text("SELECT version_num FROM public.alembic_version")
            ).scalar_one()
            return health(revision == "010_minimum_rating")
    except (SQLAlchemyError, RuntimeError):
        return health(False)
