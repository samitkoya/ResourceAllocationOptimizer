/*
  PostgreSQL Database Schema — AI Resource Allocation Optimizer

  AWS Implementation:
  -------------------
  • Service:   Amazon RDS for PostgreSQL 15.x
  • Instance:  db.t3.medium (2 vCPU, 4 GB RAM)
  • Storage:   gp3 SSD, 100 GB, auto-scaling to 500 GB
  • HA:        Multi-AZ deployment (automatic failover)
  • Backups:   Automated daily snapshots, 30-day retention
  • Encryption: AWS KMS (at rest), TLS 1.3 (in transit)
  • Extensions: PostGIS (geospatial), TimescaleDB (time-series)

  How to deploy on AWS:
  1. Create an RDS PostgreSQL instance via the AWS Console or Terraform.
  2. Connect with psql:
       psql -h <rds-endpoint> -U admin -d resource_allocation
  3. Run this entire file:
       \i schema.sql
  4. Verify tables:
       \dt
*/

-- ===========================================
--  TABLE 1: Panchayats (Village Profiles)
-- ===========================================
CREATE TABLE IF NOT EXISTS panchayats (
    panchayat_id   VARCHAR(50) PRIMARY KEY,
    name           VARCHAR(200) NOT NULL,
    state          VARCHAR(50)  NOT NULL,
    district       VARCHAR(100) NOT NULL,
    population     INTEGER      NOT NULL CHECK (population > 0),
    rural_classification BOOLEAN NOT NULL DEFAULT TRUE,

    -- Demographics
    sc_population       INTEGER DEFAULT 0,
    st_population       INTEGER DEFAULT 0,
    obc_population      INTEGER DEFAULT 0,
    general_population  INTEGER DEFAULT 0,
    literacy_rate       DECIMAL(5,2) CHECK (literacy_rate BETWEEN 0 AND 100),
    income_level        VARCHAR(20) DEFAULT 'bpl',

    -- Operational
    utilization_rate    DECIMAL(3,2) DEFAULT 0.75
                        CHECK (utilization_rate BETWEEN 0 AND 1),

    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
--  TABLE 2: Allocation Requests
-- ===========================================
CREATE TABLE IF NOT EXISTS allocation_requests (
    request_id      VARCHAR(50) PRIMARY KEY,
    panchayat_id    VARCHAR(50) NOT NULL
                    REFERENCES panchayats(panchayat_id) ON DELETE CASCADE,
    submitted_by    VARCHAR(100) NOT NULL,
    submission_date TIMESTAMP    NOT NULL,
    amount_requested DECIMAL(15,2) NOT NULL CHECK (amount_requested > 0),
    purpose         TEXT         NOT NULL,
    category        VARCHAR(50)  NOT NULL,
    urgency_level   VARCHAR(20)  NOT NULL,
    status          VARCHAR(20)  NOT NULL DEFAULT 'pending',

    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
--  TABLE 3: Allocations (Approved Decisions)
-- ===========================================
CREATE TABLE IF NOT EXISTS allocations (
    allocation_id   VARCHAR(50)  PRIMARY KEY,
    request_id      VARCHAR(50)
                    REFERENCES allocation_requests(request_id),
    panchayat_id    VARCHAR(50)  NOT NULL
                    REFERENCES panchayats(panchayat_id),
    amount_allocated DECIMAL(15,2) NOT NULL CHECK (amount_allocated >= 0),
    solution_id     VARCHAR(50)  NOT NULL,
    approved_by     VARCHAR(100) NOT NULL,
    approval_date   TIMESTAMP    NOT NULL,
    fiscal_year     VARCHAR(10)  NOT NULL,

    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
--  TABLE 4: Outcomes (Actual vs Predicted)
-- ===========================================
CREATE TABLE IF NOT EXISTS outcomes (
    outcome_id              VARCHAR(50) PRIMARY KEY,
    allocation_id           VARCHAR(50)
                            REFERENCES allocations(allocation_id),
    actual_impact           DECIMAL(10,2),
    predicted_impact        DECIMAL(10,2),
    employment_generated    INTEGER DEFAULT 0,
    infrastructure_completed INTEGER DEFAULT 0,
    services_delivered      INTEGER DEFAULT 0,
    citizen_satisfaction    DECIMAL(3,2)
                            CHECK (citizen_satisfaction BETWEEN 0 AND 5),
    measurement_date        TIMESTAMP NOT NULL,

    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
--  TABLE 5: Bias Audit Logs
-- ===========================================
CREATE TABLE IF NOT EXISTS bias_audit_logs (
    audit_id                     VARCHAR(50) PRIMARY KEY,
    solution_id                  VARCHAR(50)  NOT NULL,
    demographic_parity_difference DECIMAL(5,4),
    equal_opportunity_difference  DECIMAL(5,4),
    disparate_impact_ratio        DECIMAL(5,4),
    rural_allocation_percentage   DECIMAL(5,2),
    gini_coefficient              DECIMAL(5,4),
    flagged                       BOOLEAN NOT NULL DEFAULT FALSE,
    audit_date                    TIMESTAMP NOT NULL,

    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
--  TABLE 6: Appeals (Grievances)
-- ===========================================
CREATE TABLE IF NOT EXISTS appeals (
    appeal_id       VARCHAR(50) PRIMARY KEY,
    allocation_id   VARCHAR(50)
                    REFERENCES allocations(allocation_id),
    appellant_name  VARCHAR(200) NOT NULL,
    appeal_reason   TEXT         NOT NULL,
    status          VARCHAR(20)  NOT NULL DEFAULT 'pending',
    submitted_date  TIMESTAMP    NOT NULL,
    resolved_date   TIMESTAMP,
    resolution      TEXT,

    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ===========================================
--  INDEXES  (for query performance)
-- ===========================================
CREATE INDEX IF NOT EXISTS idx_requests_panchayat
    ON allocation_requests(panchayat_id);

CREATE INDEX IF NOT EXISTS idx_requests_status
    ON allocation_requests(status);

CREATE INDEX IF NOT EXISTS idx_allocations_panchayat
    ON allocations(panchayat_id);

CREATE INDEX IF NOT EXISTS idx_allocations_fiscal_year
    ON allocations(fiscal_year);

CREATE INDEX IF NOT EXISTS idx_outcomes_allocation
    ON outcomes(allocation_id);

CREATE INDEX IF NOT EXISTS idx_appeals_allocation
    ON appeals(allocation_id);

CREATE INDEX IF NOT EXISTS idx_appeals_status
    ON appeals(status);

CREATE INDEX IF NOT EXISTS idx_bias_audit_solution
    ON bias_audit_logs(solution_id);
