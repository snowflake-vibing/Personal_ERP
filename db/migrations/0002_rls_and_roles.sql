-- Functional Memory v0.1 — Least-Privilege Roles & Row-Level Security (Draft)
-- Enforces owner isolation via app.current_owner_id and sensitivity ceiling via app.max_sensitivity.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'erp_reader') THEN
        CREATE ROLE erp_reader NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'erp_writer') THEN
        CREATE ROLE erp_writer NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'erp_owner') THEN
        CREATE ROLE erp_owner NOLOGIN;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO erp_reader, erp_writer, erp_owner;

-- Least-privilege table grants
GRANT SELECT ON
    workflow_runs, personal_context, goals, observations,
    event_logs, state_snapshots, decision_logs, review_results,
    feedback, audit_logs
TO erp_reader;

GRANT SELECT, INSERT, UPDATE ON
    workflow_runs, personal_context, goals, observations,
    state_snapshots, decision_logs, review_results, feedback
TO erp_writer;

-- event_logs and audit_logs are append-only for writers
GRANT SELECT, INSERT ON event_logs, audit_logs TO erp_writer;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO erp_owner;

-- Helper function to map sensitivity_level to an integer rank for RLS ceiling checks
CREATE OR REPLACE FUNCTION sensitivity_rank(level TEXT)
RETURNS INTEGER AS $$
BEGIN
    RETURN CASE level
        WHEN 'public_safe' THEN 1
        WHEN 'internal' THEN 2
        WHEN 'sensitive' THEN 3
        WHEN 'restricted' THEN 4
        ELSE 99
    END;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Enable RLS on all tables
ALTER TABLE workflow_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE personal_context ENABLE ROW LEVEL SECURITY;
ALTER TABLE goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE observations ENABLE ROW LEVEL SECURITY;
ALTER TABLE event_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE state_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE decision_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE review_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- Owner isolation policies
CREATE POLICY owner_isolation_workflow_runs ON workflow_runs
    USING (owner_id = current_setting('app.current_owner_id', true))
    WITH CHECK (owner_id = current_setting('app.current_owner_id', true));

CREATE POLICY owner_isolation_personal_context ON personal_context
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_goals ON goals
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_observations ON observations
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_event_logs ON event_logs
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_state_snapshots ON state_snapshots
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_decision_logs ON decision_logs
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_review_results ON review_results
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_feedback ON feedback
    USING (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    )
    WITH CHECK (
        owner_id = current_setting('app.current_owner_id', true)
        AND sensitivity_rank(sensitivity_level) <= sensitivity_rank(COALESCE(NULLIF(current_setting('app.max_sensitivity', true), ''), 'internal'))
    );

CREATE POLICY owner_isolation_audit_logs ON audit_logs
    USING (owner_id = current_setting('app.current_owner_id', true))
    WITH CHECK (owner_id = current_setting('app.current_owner_id', true));
