"""FastAPI application entry point for Microstock Engine."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    assets_router,
    dashboard_router,
    health_router,
    marketplace_router,
    production_router,
    qc_metadata_router,
    research_router,
    reviews_router,
    system_router,
)

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="Local Microstock Engine API for motion & stock video asset production.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(dashboard_router)
    application.include_router(research_router)
    application.include_router(production_router)
    application.include_router(qc_metadata_router)
    application.include_router(reviews_router)
    application.include_router(marketplace_router)
    application.include_router(assets_router)
    application.include_router(system_router)

    @application.get("/")
    def root() -> dict[str, str]:
        return {
            "app": settings.app_name,
            "version": "0.2.0",
            "health": "/api/health",
            "docs": "/docs",
        }

    return application


app = create_app()

