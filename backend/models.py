"""
models.py — SQLAlchemy ORM models.

Mirrors docs/schema.sql exactly, with two additions authorised by the
multi-tenant implementation:
  • api_keys table   — stores hashed webhook authentication tokens per org.
  • needs_review col — Boolean on classifications; stored for query convenience
                       (equivalent to engine_category_code = 'BAIXA CONFIANÇA - REVISAR').

Tenant isolation: every table except Organization carries tenant_id.
All queries in application code must filter by tenant_id — see auth/dependencies.py.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey,
    Index, Integer, Numeric, SmallInteger, String, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from db import Base


class Organization(Base):
    __tablename__ = "organizations"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name       = Column(String(255), nullable=False)
    # VARCHAR not PG ENUM: new industries require no schema migration.
    industry   = Column(String(100), nullable=False)
    slug       = Column(String(100), unique=True, nullable=False)
    is_active  = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow,
                        onupdate=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id       = Column(UUID(as_uuid=True),
                             ForeignKey("organizations.id", ondelete="CASCADE"),
                             nullable=False)
    email           = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    # CHECK not PG ENUM: adding a role is one ALTER TABLE, not ALTER TYPE + migration.
    role            = Column(String(20), nullable=False)
    is_active       = Column(Boolean, nullable=False, default=True)
    created_at      = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at      = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow,
                             onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
        CheckConstraint("role IN ('admin', 'executive', 'analyst')", name="ck_users_role"),
        Index("idx_users_tenant_id", "tenant_id"),
    )


class ApiKey(Base):
    """
    Per-tenant API keys for webhook / programmatic ingest.

    key_hash: SHA-256 hex digest of the raw key. The raw key is shown to the
    admin exactly once (at creation) and never stored.
    """
    __tablename__ = "api_keys"

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id    = Column(UUID(as_uuid=True),
                          ForeignKey("organizations.id", ondelete="CASCADE"),
                          nullable=False)
    label        = Column(String(255))
    key_hash     = Column(String(64), nullable=False, unique=True)   # SHA-256 = 64 hex chars
    is_active    = Column(Boolean, nullable=False, default=True)
    created_at   = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    last_used_at = Column(DateTime(timezone=True))

    __table_args__ = (Index("idx_api_keys_tenant_id", "tenant_id"),)


class Source(Base):
    __tablename__ = "sources"

    id        = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True),
                       ForeignKey("organizations.id", ondelete="CASCADE"),
                       nullable=False)
    channel   = Column(String(50), nullable=False)
    label     = Column(String(255))
    # JSON bag for channel-specific config; stays stable as channels evolve.
    config    = Column(JSONB)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "channel IN ('manual_upload', 'email', 'webhook', 'api')",
            name="ck_sources_channel",
        ),
        Index("idx_sources_tenant_id", "tenant_id"),
    )


class Complaint(Base):
    __tablename__ = "complaints"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id   = Column(UUID(as_uuid=True),
                         ForeignKey("organizations.id", ondelete="CASCADE"),
                         nullable=False)
    source_id   = Column(UUID(as_uuid=True),
                         ForeignKey("sources.id", ondelete="SET NULL"),
                         nullable=True)
    # raw_text always stores the PII-redacted version; unredacted text is never persisted.
    raw_text    = Column(Text, nullable=False)
    external_id = Column(String(255))
    ingested_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    # Column attribute named metadata_ to avoid collision with SQLAlchemy's
    # MetaData object; maps to the DB column named "metadata".
    metadata_   = Column("metadata", JSONB)

    __table_args__ = (
        Index("idx_complaints_tenant_id", "tenant_id"),
        # Supports "all complaints for tenant X in date range" queries.
        Index("idx_complaints_tenant_ingested", "tenant_id", "ingested_at"),
    )


class Classification(Base):
    __tablename__ = "classifications"

    id                     = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id              = Column(UUID(as_uuid=True),
                                    ForeignKey("organizations.id", ondelete="CASCADE"),
                                    nullable=False)
    complaint_id           = Column(UUID(as_uuid=True),
                                    ForeignKey("complaints.id", ondelete="CASCADE"),
                                    nullable=False)
    # Verbatim engine output — never transformed.
    engine_category_code   = Column(String(255), nullable=False)
    # NUMERIC(5,4): stores 0.9123 without floating-point drift.
    similarity_score       = Column(Numeric(5, 4), nullable=False)
    matched_reference_text = Column(Text)
    # Denormalized at write time to avoid threshold re-computation per query.
    confidence_tier        = Column(String(10), nullable=False)
    # True when engine_category_code == 'BAIXA CONFIANÇA - REVISAR'.
    # Stored for query convenience; derivable from engine_category_code.
    needs_review           = Column(Boolean, nullable=False, default=False)
    # Partial unique index (defined in migration) enforces one current
    # classification per complaint at DB level.
    is_current             = Column(Boolean, nullable=False, default=True)
    classified_at          = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("confidence_tier IN ('high', 'medium', 'low')", name="ck_classifications_tier"),
        CheckConstraint("similarity_score BETWEEN 0 AND 1", name="ck_classifications_score"),
        Index("idx_classifications_tenant_id", "tenant_id"),
        Index("idx_classifications_complaint_id", "complaint_id"),
        # Partial unique index cannot be expressed via __table_args__ in SQLAlchemy;
        # it is created explicitly in the Alembic migration.
    )


class Category(Base):
    __tablename__ = "categories"

    id                   = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id            = Column(UUID(as_uuid=True),
                                  ForeignKey("organizations.id", ondelete="CASCADE"),
                                  nullable=False)
    # Must match the string the engine writes to engine_category_code.
    engine_category_code = Column(String(255), nullable=False)
    display_name         = Column(String(255), nullable=False)
    risk_tier            = Column(String(100))
    is_active            = Column(Boolean, nullable=False, default=True)
    created_at           = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("tenant_id", "engine_category_code", name="uq_categories_tenant_code"),
        Index("idx_categories_tenant_id", "tenant_id"),
    )


class ClassificationFeedback(Base):
    __tablename__ = "classification_feedback"

    id                      = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id               = Column(UUID(as_uuid=True),
                                     ForeignKey("organizations.id", ondelete="CASCADE"),
                                     nullable=False)
    classification_id       = Column(UUID(as_uuid=True),
                                     ForeignKey("classifications.id", ondelete="CASCADE"),
                                     nullable=False)
    submitted_by            = Column(UUID(as_uuid=True),
                                     ForeignKey("users.id"),
                                     nullable=True)
    suggested_category_code = Column(String(255), nullable=False)
    reason                  = Column(Text)
    submitted_at            = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_cf_tenant_id", "tenant_id"),
        Index("idx_cf_classification_id", "classification_id"),
    )


class AnomalyScore(Base):
    """
    Nightly per-tenant anomaly scores per complaint category.

    Written by the APScheduler batch job; read by the /api/insights/weekly view.
    action_sentence is cached GPT-4o-mini output (one sentence in Portuguese).
    alert_sent_at records when the email/Slack alert was dispatched (for 7-day cooldown).
    """
    __tablename__ = "anomaly_scores"

    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id        = Column(UUID(as_uuid=True),
                              ForeignKey("organizations.id", ondelete="CASCADE"),
                              nullable=False)
    category_code    = Column(String(255), nullable=False)
    # ISO week start (Monday 00:00 UTC) — cache key for action_sentence
    week_start       = Column(Date, nullable=False)
    computed_at      = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    z_score          = Column(Numeric(8, 4), nullable=False)
    percent_increase = Column(Numeric(8, 4), nullable=False)
    vol_7d           = Column(Integer, nullable=False)
    vol_28d_daily    = Column(Numeric(10, 4), nullable=False)  # baseline daily mean
    is_alertable     = Column(Boolean, nullable=False, default=False)
    action_sentence  = Column(Text, nullable=True)             # cached Portuguese sentence
    alert_sent_at    = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_anomaly_tenant_id", "tenant_id"),
        Index("idx_anomaly_tenant_category_week", "tenant_id", "category_code", "week_start"),
    )


class UsageCounter(Base):
    __tablename__ = "usage_counters"

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id           = Column(UUID(as_uuid=True),
                                 ForeignKey("organizations.id", ondelete="CASCADE"),
                                 nullable=False)
    period_year         = Column(SmallInteger, nullable=False)
    period_month        = Column(SmallInteger, nullable=False)
    complaints_ingested = Column(Integer, nullable=False, default=0)
    classifications_run = Column(Integer, nullable=False, default=0)
    updated_at          = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("period_month BETWEEN 1 AND 12", name="ck_usage_month"),
        UniqueConstraint("tenant_id", "period_year", "period_month", name="uq_usage_tenant_period"),
        Index("idx_usage_counters_tenant_id", "tenant_id"),
    )
