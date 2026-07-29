"""FastAPI application entrypoint.

Wires together configuration, CORS, database bootstrapping, the API router and a
health check. Run locally with:

    uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.requests import Request

from app.api.routes import router
from app.config import settings
from app.database import init_db
from app.services.llm import LLMError
from app.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (%s)", settings.app_name, settings.environment)
    try:
        init_db()
    except Exception as exc:  # noqa: BLE001 - allow startup without DB in dev
        logger.error("DB init failed (continuing): %s", exc)
    # Warm the LangGraph compilation so the first request is fast.
    try:
        from app.workflow.graph import get_workflow

        get_workflow()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Workflow warmup skipped: %s", exc)
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI-powered Customer Complaint Management System for pharma QMS.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.api_prefix)


@app.exception_handler(LLMError)
async def llm_error_handler(request: Request, exc: LLMError):
    logger.error("Unhandled LLM error: %s", exc)
    return JSONResponse(status_code=502, content={"detail": f"AI service error: {exc}"})


@app.get("/health", tags=["system"])
async def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "llm_configured": bool(settings.groq_api_key),
        "model": settings.llm_model,
    }


@app.get("/", tags=["system"])
async def root() -> dict:
    return {"message": settings.app_name, "docs": "/docs", "health": "/health"}
