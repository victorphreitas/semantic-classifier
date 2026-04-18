-- ============================================================
-- Complaint Intelligence — Multi-Tenant PostgreSQL Schema
-- ============================================================
-- Design principles:
--   • Every table except organizations carries tenant_id + an index on it.
--     This keeps every query tenant-scoped and supports future row-level
--     security (RLS) policies without schema changes.
--   • industry is VARCHAR, not a PG ENUM. A PG ENUM requires ALTER TYPE for
--     each new vertical; a VARCHAR column is forward-compatible out of the box.
--   • UUIDs as PKs throughout: safe for distributed generation, no sequence
--     contention on high-ingest paths, opaque in URLs.
--   • engine_category_code stores the engine's raw output value verbatim
--     (e.g. "Cancelamento", "BAIXA CONFIANÇA - REVISAR"). The categories table
--     translates these codes into tenant-specific display names — no mutation
--     of engine output is ever needed.
-- ============================================================

-- Enable UUID generation (PostgreSQL 13+: gen_random_uuid() is built-in;
-- older versions need: CREATE EXTENSION IF NOT EXISTS "pgcrypto";)


-- ------------------------------------------------------------
-- 1. ORGANIZATIONS (Tenants)
-- ------------------------------------------------------------
-- Root of the multi-tenant hierarchy. One row per customer account.
-- No tenant_id FK here — this IS the tenant table.
CREATE TABLE organizations (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    -- industry is a free-text label, not a fixed enum, so new verticals
    -- (banking, cable, utilities, healthcare, …) never require a migration.
    industry        VARCHAR(100) NOT NULL,
    -- slug is the URL-safe, human-readable tenant identifier used in
    -- subdomain routing and audit logs (e.g. "acme-bank").
    slug            VARCHAR(100) UNIQUE NOT NULL,
    is_active       BOOLEAN     NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ------------------------------------------------------------
-- 2. USERS
-- ------------------------------------------------------------
-- Platform users, each scoped to exactly one organization.
-- Roles are enforced by CHECK rather than PG ENUM so adding a new role
-- (e.g. "auditor") is a single ALTER TABLE, not an ALTER TYPE + migrate.
CREATE TABLE users (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email           VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    -- Role is scoped to the organization row; a user cannot be an admin
    -- in one org and an analyst in another — that would require a
    -- separate user_org_roles junction table (out of scope here).
    role            VARCHAR(20)  NOT NULL CHECK (role IN ('admin', 'executive', 'analyst')),
    is_active       BOOLEAN      NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    -- Email uniqueness is per-tenant, not global; the same email can
    -- exist across different organizations (common in agencies / resellers).
    UNIQUE (tenant_id, email)
);
CREATE INDEX idx_users_tenant_id ON users(tenant_id);


-- ------------------------------------------------------------
-- 3. SOURCES
-- ------------------------------------------------------------
-- Ingestion channels for a tenant. A source names *how* complaints
-- arrived (manual_upload, email, webhook, api). config holds
-- channel-specific settings (e.g. webhook signing secret, email filter)
-- as a JSON bag so the table stays stable as channel types evolve.
CREATE TABLE sources (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    channel     VARCHAR(50)  NOT NULL
                    CHECK (channel IN ('manual_upload', 'email', 'webhook', 'api')),
    -- Human-readable label the tenant assigns ("Customer Portal Uploads",
    -- "Zendesk Webhook", etc.)
    label       VARCHAR(255),
    -- Arbitrary JSON config bag: webhook URL, email address filter,
    -- API key hash, etc. NULL is valid for manual_upload with no config.
    config      JSONB,
    is_active   BOOLEAN      NOT NULL DEFAULT true,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_sources_tenant_id ON sources(tenant_id);


-- ------------------------------------------------------------
-- 4. COMPLAINTS
-- ------------------------------------------------------------
-- One row per individual complaint text ingested.
-- raw_text is stored as received; the engine never mutates it.
-- metadata is a flexible JSON bag for channel-specific fields
-- (customer_id, region, product_line, ticket_number, etc.) that vary
-- by industry and source — avoids wide sparse columns.
CREATE TABLE complaints (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    -- source_id is nullable: complaints can be ingested before a formal
    -- source record exists, or migrated in bulk without a source context.
    source_id   UUID        REFERENCES sources(id) ON DELETE SET NULL,
    raw_text    TEXT        NOT NULL,
    -- external_id is the record identifier in the originating system
    -- (CRM ticket number, email message-id, etc.). NULL if not applicable.
    external_id VARCHAR(255),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    metadata    JSONB
);
CREATE INDEX idx_complaints_tenant_id ON complaints(tenant_id);
-- Composite index supports the most common query pattern:
-- "give me all complaints for this tenant in date range X–Y"
CREATE INDEX idx_complaints_tenant_ingested ON complaints(tenant_id, ingested_at DESC);


-- ------------------------------------------------------------
-- 5. CLASSIFICATIONS
-- ------------------------------------------------------------
-- Raw engine output, 1:N per complaint (a complaint may be reclassified
-- when the engine is re-run against updated training data).
-- The engine contract produces exactly three output fields per row:
--   • Classificação Sugerida  → engine_category_code
--   • Score Semantico         → similarity_score
--   • Observação de Referência (Match) → matched_reference_text
-- These are stored verbatim; no transformation is applied.
CREATE TABLE classifications (
    id                      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id               UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    complaint_id            UUID        NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    -- Verbatim string from the engine. May be a human-readable category
    -- label or the sentinel value "BAIXA CONFIANÇA - REVISAR" when the
    -- cosine score falls below the 0.70 threshold.
    engine_category_code    VARCHAR(255) NOT NULL,
    -- NUMERIC(5,4): stores values like 0.9123 without floating-point drift.
    -- The engine guarantees a value in [0.0, 1.0].
    similarity_score        NUMERIC(5,4) NOT NULL CHECK (similarity_score BETWEEN 0 AND 1),
    -- The training record that produced this match; useful for audit trails
    -- and for analysts reviewing low-confidence results.
    matched_reference_text  TEXT,
    -- Denormalized confidence tier derived from similarity_score at write time.
    -- Avoids recomputing thresholds in every query.
    -- high: score >= 0.80 | medium: 0.70–0.79 | low: < 0.70
    confidence_tier         VARCHAR(10)  NOT NULL CHECK (confidence_tier IN ('high', 'medium', 'low')),
    -- is_current tracks the active classification for this complaint.
    -- When a complaint is reclassified, the old row is set to false and
    -- a new row is inserted with is_current = true.
    -- The partial unique index below enforces at most one current
    -- classification per complaint at the DB level.
    is_current              BOOLEAN      NOT NULL DEFAULT true,
    classified_at           TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_classifications_tenant_id ON classifications(tenant_id);
CREATE INDEX idx_classifications_complaint_id ON classifications(complaint_id);
-- Partial unique index: guarantees exactly one current classification per
-- complaint without locking all historical rows during reclassification.
CREATE UNIQUE INDEX idx_classifications_one_current
    ON classifications(complaint_id)
    WHERE is_current = true;


-- ------------------------------------------------------------
-- 6. CATEGORIES
-- ------------------------------------------------------------
-- Tenant-configurable translation layer between engine output codes and
-- human-readable display names. Each tenant maps the engine's raw
-- category strings to labels appropriate for their industry and
-- assigns their own risk tier labels.
--
-- This table does NOT dictate what the engine returns — it only controls
-- how engine output is presented in the UI and reports.
CREATE TABLE categories (
    id                      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id               UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    -- Must match the string the engine places in engine_category_code.
    -- The JOIN is: classifications.engine_category_code = categories.engine_category_code
    -- scoped to the same tenant_id.
    engine_category_code    VARCHAR(255) NOT NULL,
    -- The tenant's preferred display name for this code in their industry
    -- context (e.g. a bank may rename "Cancelamento" → "Account Closure").
    display_name            VARCHAR(255) NOT NULL,
    -- Tenant-defined risk tier label for this category.
    -- NULL means the tenant accepts the default classification logic.
    risk_tier               VARCHAR(100),
    is_active               BOOLEAN      NOT NULL DEFAULT true,
    created_at              TIMESTAMPTZ  NOT NULL DEFAULT now(),
    -- A tenant can only define one mapping per engine code.
    UNIQUE (tenant_id, engine_category_code)
);
CREATE INDEX idx_categories_tenant_id ON categories(tenant_id);


-- ------------------------------------------------------------
-- 7. CLASSIFICATION_FEEDBACK
-- ------------------------------------------------------------
-- User-submitted corrections for quality tracking only.
-- This data is NEVER fed back to the engine or used for retraining.
-- Its purpose: measure classification accuracy per tenant, per category,
-- per confidence tier — surfaced to admins as a quality dashboard.
CREATE TABLE classification_feedback (
    id                      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id               UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    classification_id       UUID        NOT NULL REFERENCES classifications(id) ON DELETE CASCADE,
    submitted_by            UUID        NOT NULL REFERENCES users(id),
    -- The category code the user believes is correct.
    suggested_category_code VARCHAR(255) NOT NULL,
    -- Optional free-text explanation from the analyst (e.g. "This is a
    -- billing dispute, not a network complaint").
    reason                  TEXT,
    submitted_at            TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_classification_feedback_tenant_id ON classification_feedback(tenant_id);
CREATE INDEX idx_classification_feedback_classification_id ON classification_feedback(classification_id);


-- ------------------------------------------------------------
-- 8. USAGE_COUNTERS
-- ------------------------------------------------------------
-- Per-tenant, per-calendar-month usage tracking for future billing.
-- Incremented atomically via INSERT ... ON CONFLICT DO UPDATE (upsert)
-- at ingestion/classification time — no separate aggregation job needed
-- for the counters themselves.
--
-- complaints_ingested: incremented when rows are written to complaints.
-- classifications_run: incremented when rows are written to classifications
--   (including reclassifications — each engine invocation counts).
CREATE TABLE usage_counters (
    id                      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id               UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    period_year             SMALLINT    NOT NULL,
    period_month            SMALLINT    NOT NULL CHECK (period_month BETWEEN 1 AND 12),
    complaints_ingested     INTEGER     NOT NULL DEFAULT 0,
    classifications_run     INTEGER     NOT NULL DEFAULT 0,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- One row per tenant per calendar month.
    UNIQUE (tenant_id, period_year, period_month)
);
CREATE INDEX idx_usage_counters_tenant_id ON usage_counters(tenant_id);
