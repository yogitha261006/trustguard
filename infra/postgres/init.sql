-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Audit log table (append-only via trigger)
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent VARCHAR(50) NOT NULL,
    input_features_hash VARCHAR(64) NOT NULL,
    model_version VARCHAR(20) NOT NULL,
    decision VARCHAR(20) NOT NULL,
    confidence FLOAT NOT NULL,
    feature_attribution JSONB NOT NULL DEFAULT '{}',
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    human_readable_reason TEXT,
    model_tier VARCHAR(20) NOT NULL,
    cost_estimate_usd FLOAT NOT NULL DEFAULT 0,
    prev_hash VARCHAR(64) NOT NULL,
    entry_hash VARCHAR(64) NOT NULL,
    seller_id VARCHAR(100),  -- PII: encrypted
    buyer_id VARCHAR(100),   -- PII: encrypted
    data_region VARCHAR(20) NOT NULL DEFAULT 'in-only',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Prevent UPDATE and DELETE on audit_log (immutability)
CREATE OR REPLACE FUNCTION prevent_audit_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit log is append-only. Modification of entry % is not permitted.', OLD.id;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_log_immutable
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();

-- User consent table (DPDP Act)
CREATE TABLE IF NOT EXISTS user_consent (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(100) NOT NULL,
    consent_type VARCHAR(50) NOT NULL,  -- 'fraud_detection', 'data_processing', 'marketing'
    granted BOOLEAN NOT NULL,
    granted_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    ip_address VARCHAR(45),  -- PII
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, consent_type)
);

-- MSRP reference table
CREATE TABLE IF NOT EXISTS msrp_reference (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    brand VARCHAR(100) NOT NULL,
    category VARCHAR(100) NOT NULL,
    product_name VARCHAR(200),
    msrp_inr FLOAT NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(brand, category, product_name)
);

-- Seller profiles (for fairness evaluation)
CREATE TABLE IF NOT EXISTS seller_profiles (
    seller_id VARCHAR(100) PRIMARY KEY,
    account_age_days INTEGER NOT NULL DEFAULT 0,
    transaction_count INTEGER NOT NULL DEFAULT 0,
    tier VARCHAR(20) GENERATED ALWAYS AS (
        CASE WHEN account_age_days < 90 OR transaction_count < 50 THEN 'new' ELSE 'established' END
    ) STORED,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Review ring clusters
CREATE TABLE IF NOT EXISTS ring_clusters (
    cluster_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    cluster_size INTEGER NOT NULL,
    product_ids TEXT[] NOT NULL,
    reviewer_ids TEXT[] NOT NULL,
    confidence FLOAT NOT NULL,
    suppressed_reviews INTEGER NOT NULL DEFAULT 0
);

-- Inference cost log
CREATE TABLE IF NOT EXISTS inference_cost_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent VARCHAR(50) NOT NULL,
    model_tier VARCHAR(20) NOT NULL,
    inference_time_ms FLOAT NOT NULL,
    token_count INTEGER,  -- NULL for non-LLM paths
    cost_usd FLOAT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed MSRP data for demo
INSERT INTO msrp_reference (brand, category, product_name, msrp_inr) VALUES
    ('Nike', 'Footwear', 'Air Max 270', 12995),
    ('Apple', 'Electronics', 'iPhone 15', 79900),
    ('Samsung', 'Electronics', 'Galaxy S24', 74999),
    ('Levi''s', 'Apparel', '501 Jeans', 4999),
    ('Sony', 'Electronics', 'WH-1000XM5', 26990),
    ('Adidas', 'Footwear', 'Ultraboost 23', 16999),
    ('Gucci', 'Accessories', 'GG Belt', 45000),
    ('Zara', 'Apparel', 'Blazer', 5990)
ON CONFLICT DO NOTHING;

-- Seed seller profiles for demo
INSERT INTO seller_profiles (seller_id, account_age_days, transaction_count) VALUES
    ('seller_new_001', 15, 8),
    ('seller_new_002', 45, 23),
    ('seller_est_001', 180, 520),
    ('seller_est_002', 365, 1240)
ON CONFLICT DO NOTHING;

-- Indexes
CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_log_agent ON audit_log(agent);
CREATE INDEX IF NOT EXISTS idx_audit_log_decision ON audit_log(decision);
CREATE INDEX IF NOT EXISTS idx_audit_log_seller ON audit_log(seller_id);
CREATE INDEX IF NOT EXISTS idx_cost_log_agent ON inference_cost_log(agent, timestamp DESC);
