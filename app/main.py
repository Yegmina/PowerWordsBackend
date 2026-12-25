"""
Main FastAPI application module for PowerWords AI Backend v2.0.
"""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.api import api_router
from app.core.config import settings
from app.database.connection import db

logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    if db.health_check():
        logger.info("Supabase database connected")
    else:
        logger.info("Running with stateless/in-memory session & book cache (Supabase offline/paused)")
    yield
    logger.info("Shutting down application")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_credentials,
    allow_methods=settings.cors_methods,
    allow_headers=settings.cors_headers,
)

app.include_router(api_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "models": {
            "cheap": settings.gemini_default_model,
            "gemini4": settings.gemini_quality_model,
        },
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Returns 'healthy' whenever the FastAPI server is ready to serve requests
    (even if Supabase free-tier is paused, since stateless & Gemini AI fallback are active).
    """
    db_healthy = db.is_available()
    gemini_ready = bool(settings.gemini_api_key)

    return {
        "status": "healthy",
        "app": {
            "name": settings.app_name,
            "version": settings.app_version,
        },
        "database": {
            "status": "connected" if db_healthy else "memory_fallback_active",
        },
        "gemini": {
            "status": "configured" if gemini_ready else "not_configured",
            "default_model": settings.gemini_default_model,
            "quality_model": settings.gemini_quality_model,
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
