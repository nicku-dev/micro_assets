from app.routers.assets import router as assets_router
from app.routers.dashboard import router as dashboard_router
from app.routers.health import router as health_router
from app.routers.marketplace import router as marketplace_router
from app.routers.production import router as production_router
from app.routers.qc_metadata import router as qc_metadata_router
from app.routers.research import router as research_router
from app.routers.reviews import router as reviews_router
from app.routers.system import router as system_router

__all__ = [
    "assets_router",
    "dashboard_router",
    "health_router",
    "marketplace_router",
    "production_router",
    "qc_metadata_router",
    "research_router",
    "reviews_router",
    "system_router",
]
