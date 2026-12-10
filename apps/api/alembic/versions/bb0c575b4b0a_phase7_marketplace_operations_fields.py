"""phase7_marketplace_operations_fields

Revision ID: bb0c575b4b0a
Revises: 8cd171fb0665
Create Date: 2026-12-10 11:23:41.757466
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "bb0c575b4b0a"
down_revision: Union[str, Sequence[str], None] = "8cd171fb0665"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("sales_records", schema=None) as batch_op:
        batch_op.add_column(sa.Column("asset_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("marketplace", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("reporting_period", sa.String(length=32), nullable=True))
        batch_op.add_column(
            sa.Column(
                "is_deleted",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.create_index(batch_op.f("ix_sales_records_asset_id"), ["asset_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_sales_records_is_deleted"), ["is_deleted"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_sales_records_marketplace"), ["marketplace"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_sales_records_reporting_period"), ["reporting_period"], unique=False
        )
        batch_op.create_foreign_key(
            "fk_sales_records_asset_id", "assets", ["asset_id"], ["id"], ondelete="SET NULL"
        )

    with op.batch_alter_table("upload_records", schema=None) as batch_op:
        batch_op.add_column(sa.Column("asset_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("marketplace", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("review_date", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("acceptance_date", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("rejection_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("rejection_category", sa.String(length=48), nullable=True))
        batch_op.create_index(batch_op.f("ix_upload_records_asset_id"), ["asset_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_upload_records_marketplace"), ["marketplace"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_upload_records_rejection_category"),
            ["rejection_category"],
            unique=False,
        )
        batch_op.create_foreign_key(
            "fk_upload_records_asset_id", "assets", ["asset_id"], ["id"], ondelete="RESTRICT"
        )


def downgrade() -> None:
    with op.batch_alter_table("upload_records", schema=None) as batch_op:
        batch_op.drop_constraint("fk_upload_records_asset_id", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_upload_records_rejection_category"))
        batch_op.drop_index(batch_op.f("ix_upload_records_marketplace"))
        batch_op.drop_index(batch_op.f("ix_upload_records_asset_id"))
        batch_op.drop_column("rejection_category")
        batch_op.drop_column("rejection_reason")
        batch_op.drop_column("acceptance_date")
        batch_op.drop_column("review_date")
        batch_op.drop_column("marketplace")
        batch_op.drop_column("asset_id")

    with op.batch_alter_table("sales_records", schema=None) as batch_op:
        batch_op.drop_constraint("fk_sales_records_asset_id", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_sales_records_reporting_period"))
        batch_op.drop_index(batch_op.f("ix_sales_records_marketplace"))
        batch_op.drop_index(batch_op.f("ix_sales_records_is_deleted"))
        batch_op.drop_index(batch_op.f("ix_sales_records_asset_id"))
        batch_op.drop_column("is_deleted")
        batch_op.drop_column("reporting_period")
        batch_op.drop_column("marketplace")
        batch_op.drop_column("asset_id")
