"""Canonical tourism layer: taxonomy, provenance, claims and import audit."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer,
    String, Text, UniqueConstraint, false, func, text, true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class TourismCategory(Base):
    __tablename__ = "tourism_categories"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    parent_key: Mapped[str | None] = mapped_column(
        ForeignKey("tourism_categories.key", ondelete="RESTRICT")
    )
    labels: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)
    is_assignable: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true())
    in_core_scope: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true())


class PlaceCategory(Base):
    """All categories of a place. places.category stays the primary one."""

    __tablename__ = "place_categories"
    __table_args__ = (
        Index(
            "uq_place_categories_one_primary", "place_id",
            unique=True, postgresql_where=text("is_primary"),
        ),
    )

    place_id: Mapped[int] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), primary_key=True
    )
    category_key: Mapped[str] = mapped_column(
        ForeignKey("tourism_categories.key", ondelete="RESTRICT"), primary_key=True, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())


class PlaceSource(Base):
    """Every source record behind a place, including merged duplicates."""

    __tablename__ = "place_sources"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_place_sources_source_source_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    place_id: Mapped[int] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    source_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    attribution: Mapped[str | None] = mapped_column(Text)
    license: Mapped[str | None] = mapped_column(String(100))
    source_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    original_values: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )


class PlaceClaim(Base):
    """One source's statement about a place. Conflicting claims coexist here;
    place_facts keeps holding the single approved value."""

    __tablename__ = "place_claims"
    __table_args__ = (
        CheckConstraint(
            "status IN ('certified', 'business_confirmed', 'third_party_reported', "
            "'partial', 'conflicting', 'explicitly_negative', 'unverified')",
            name="ck_place_claims_status",
        ),
        UniqueConstraint(
            "place_id", "claim_type", "source", "source_ref", name="uq_place_claims_source"
        ),
        Index("ix_place_claims_type_value", "claim_type", "claim_value"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    place_id: Mapped[int] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), nullable=False
    )
    claim_type: Mapped[str] = mapped_column(String(60), nullable=False)
    claim_value: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    source_ref: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    evidence_excerpt: Mapped[str | None] = mapped_column(Text)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[str | None] = mapped_column(String(120))


class VisitorInformation(Base):
    """Dated information such as an event or a fare. Never a permanent place:
    every row has a period or a date after which it must be checked again."""

    __tablename__ = "visitor_information"
    __table_args__ = (
        CheckConstraint("kind IN ('event', 'price', 'schedule', 'notice')", name="ck_visitor_information_kind"),
        CheckConstraint("valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from", name="ck_visitor_information_period"),
        UniqueConstraint("source", "source_ref", name="uq_visitor_information_source"),
        Index("ix_visitor_information_kind_valid_to", "kind", "valid_to"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    category_key: Mapped[str | None] = mapped_column(
        ForeignKey("tourism_categories.key", ondelete="RESTRICT")
    )
    place_id: Mapped[int | None] = mapped_column(
        ForeignKey("places.id", ondelete="SET NULL"), index=True
    )
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date)
    check_again_after: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    source_ref: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    attribution: Mapped[str | None] = mapped_column(Text)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DatasetRelease(Base):
    __tablename__ = "dataset_releases"
    __table_args__ = (
        CheckConstraint("status IN ('applied', 'rolled_back')", name="ck_dataset_releases_status"),
    )

    version: Mapped[str] = mapped_column(String(60), primary_key=True)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    approved_by: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DataChangeLog(Base):
    """Before/after image of each imported change. Has no foreign key to places,
    so the trail outlives deleted rows."""

    __tablename__ = "data_change_log"
    __table_args__ = (
        CheckConstraint(
            "action IN ('insert', 'update', 'delete')", name="ck_data_change_log_action"
        ),
        Index("ix_data_change_log_release", "release_version"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    release_version: Mapped[str] = mapped_column(
        ForeignKey("dataset_releases.version", ondelete="RESTRICT"), nullable=False
    )
    table_name: Mapped[str] = mapped_column(String(60), nullable=False)
    row_id: Mapped[int] = mapped_column(Integer, nullable=False)
    logical_key: Mapped[str] = mapped_column(String(700), nullable=False)
    action: Mapped[str] = mapped_column(String(10), nullable=False)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
