"""add visitor information

Events, fares and schedules with a validity period. Purely additive.

Revision ID: 8a4f1c63d2e7
Revises: 5c2e7d91ab40
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision: str = "8a4f1c63d2e7"
down_revision: Union[str, Sequence[str], None] = "5c2e7d91ab40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "visitor_information",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("category_key", sa.String(50), sa.ForeignKey("tourism_categories.key", ondelete="RESTRICT")),
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("places.id", ondelete="SET NULL")),
        sa.Column("details", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("valid_from", sa.Date()),
        sa.Column("valid_to", sa.Date()),
        sa.Column("check_again_after", sa.Date(), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("source_ref", sa.String(500), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("attribution", sa.Text()),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('event', 'price', 'schedule', 'notice')", name="ck_visitor_information_kind"),
        sa.CheckConstraint("valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from", name="ck_visitor_information_period"),
        sa.UniqueConstraint("source", "source_ref", name="uq_visitor_information_source"),
    )
    op.create_index("ix_visitor_information_place_id", "visitor_information", ["place_id"])
    op.create_index("ix_visitor_information_kind_valid_to", "visitor_information", ["kind", "valid_to"])


def downgrade() -> None:
    op.drop_table("visitor_information")
