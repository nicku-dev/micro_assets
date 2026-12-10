"""Marketplace tracking models: marketplace_accounts, upload_records, sales_records."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from shared.enums import MarketplacePlatform, SubmissionStatus


class MarketplaceAccount(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "marketplace_accounts"

    platform: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MarketplacePlatform.ADOBE_STOCK.value, index=True
    )
    account_name: Mapped[str] = mapped_column(String(150), nullable=False)
    profile_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class UploadRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "upload_records"

    asset_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("asset_versions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    marketplace_account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("marketplace_accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    submission_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=SubmissionStatus.PENDING.value, index=True
    )
    external_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class SalesRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sales_records"

    upload_record_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("upload_records.id", ondelete="SET NULL"), nullable=True, index=True
    )
    asset_version_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("asset_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    marketplace_account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("marketplace_accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sale_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    units: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    gross_revenue: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    net_revenue: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="USD")
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

