"""Export all 17 SQLAlchemy models so Alembic discovers the complete schema."""

from app.models.marketplace import MarketplaceAccount, SalesRecord, UploadRecord
from app.models.production import Asset, AssetVersion, ProductionJob, Template
from app.models.research import CreativeBrief, Idea, IdeaKeyword, Keyword, ResearchReport
from app.models.review import AssetMetadata, QCReport, Review
from app.models.system import ActivityLog, AppSetting

__all__ = [
    "Idea",
    "ResearchReport",
    "Keyword",
    "IdeaKeyword",
    "CreativeBrief",
    "Template",
    "Asset",
    "AssetVersion",
    "ProductionJob",
    "QCReport",
    "AssetMetadata",
    "Review",
    "MarketplaceAccount",
    "UploadRecord",
    "SalesRecord",
    "ActivityLog",
    "AppSetting",
]

