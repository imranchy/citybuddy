"""add canonical tourism layer

Purely additive: no existing column is changed, so application code that only
knows the previous schema keeps working before and after this revision.

Revision ID: 5c2e7d91ab40
Revises: 3d91f0e2c6a4
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision: str = "5c2e7d91ab40"
down_revision: Union[str, Sequence[str], None] = "3d91f0e2c6a4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CLAIM_STATUSES = (
    "'certified', 'business_confirmed', 'third_party_reported', 'partial', "
    "'conflicting', 'explicitly_negative', 'unverified'"
)


def upgrade() -> None:
    # Databases built with Base.metadata.create_all() carry PostgreSQL's default
    # name for this foreign key. Align it with the migration history.
    op.execute(
        """
        DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM pg_constraint
                     WHERE conname = 'staged_places_target_place_id_fkey'
                       AND conrelid = 'staged_places'::regclass) THEN
            ALTER TABLE staged_places RENAME CONSTRAINT
              staged_places_target_place_id_fkey TO fk_staged_places_target_place_id_places;
          END IF;
        END $$
        """
    )
    op.create_table(
        "tourism_categories",
        sa.Column("key", sa.String(50), primary_key=True),
        sa.Column("parent_key", sa.String(50), sa.ForeignKey("tourism_categories.key", ondelete="RESTRICT")),
        sa.Column("labels", JSONB, nullable=False),
        sa.Column("is_assignable", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("in_core_scope", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "place_categories",
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("places.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("category_key", sa.String(50), sa.ForeignKey("tourism_categories.key", ondelete="RESTRICT"), primary_key=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_place_categories_category_key", "place_categories", ["category_key"])
    op.create_index(
        "uq_place_categories_one_primary", "place_categories", ["place_id"],
        unique=True, postgresql_where=sa.text("is_primary"),
    )
    op.create_table(
        "place_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("places.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("source_id", sa.String(100), nullable=False),
        sa.Column("source_url", sa.Text()),
        sa.Column("attribution", sa.Text()),
        sa.Column("license", sa.String(100)),
        sa.Column("source_timestamp", sa.DateTime(timezone=True)),
        sa.Column("collected_at", sa.DateTime(timezone=True)),
        sa.Column("last_verified_at", sa.DateTime(timezone=True)),
        sa.Column("original_values", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.UniqueConstraint("source", "source_id", name="uq_place_sources_source_source_id"),
    )
    op.create_index("ix_place_sources_place_id", "place_sources", ["place_id"])
    op.create_table(
        "place_claims",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("places.id", ondelete="CASCADE"), nullable=False),
        sa.Column("claim_type", sa.String(60), nullable=False),
        sa.Column("claim_value", sa.String(200), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("source_ref", sa.String(500), nullable=False),
        sa.Column("source_url", sa.Text()),
        sa.Column("evidence_excerpt", sa.Text()),
        sa.Column("observed_at", sa.DateTime(timezone=True)),
        sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("verified_by", sa.String(120)),
        sa.CheckConstraint(f"status IN ({CLAIM_STATUSES})", name="ck_place_claims_status"),
        sa.UniqueConstraint("place_id", "claim_type", "source", "source_ref", name="uq_place_claims_source"),
    )
    op.create_index("ix_place_claims_type_value", "place_claims", ["claim_type", "claim_value"])
    op.create_table(
        "dataset_releases",
        sa.Column("version", sa.String(60), primary_key=True),
        sa.Column("manifest_sha256", sa.String(64), nullable=False),
        sa.Column("approved_by", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("summary", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('applied', 'rolled_back')", name="ck_dataset_releases_status"),
    )
    # No foreign key to places: the audit trail must outlive deleted rows.
    op.create_table(
        "data_change_log",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("release_version", sa.String(60), sa.ForeignKey("dataset_releases.version", ondelete="RESTRICT"), nullable=False),
        sa.Column("table_name", sa.String(60), nullable=False),
        sa.Column("row_id", sa.Integer(), nullable=False),
        sa.Column("logical_key", sa.String(700), nullable=False),
        sa.Column("action", sa.String(10), nullable=False),
        sa.Column("before", JSONB),
        sa.Column("after", JSONB),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("action IN ('insert', 'update', 'delete')", name="ck_data_change_log_action"),
    )
    op.create_index("ix_data_change_log_release", "data_change_log", ["release_version"])


def downgrade() -> None:
    for table in (
        "data_change_log", "dataset_releases", "place_claims",
        "place_sources", "place_categories", "tourism_categories",
    ):
        op.drop_table(table)
