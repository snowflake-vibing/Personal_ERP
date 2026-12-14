-- Functional Memory v0.1 — Initial Schema (Draft)
-- Authority: docs/TECHNICAL_ARCHITECTURE.md (Draft), docs/MEMORY_MODEL.md (Approved v0.1)
-- Target: PostgreSQL 16+ (compatible with Supabase managed PostgreSQL)

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Shared updated_at trigger function
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 1. workflow_runs: execution state & checkpoints for AI-agnostic continuity (Level 6 portability target)
CREATE TABLE IF NOT EXISTS workflow_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    workflow_id TEXT NOT NULL,
    workflow_version TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN (
            'Initiated',
            'Preparing',
            'Running',
            'Awaiting Human Input',
            'Paused',
            'Completed',
            'Failed',
            'Cancelled'
        )
    ),
    timebox_minutes INTEGER CHECK (timebox_minutes IS NULL OR timebox_minutes > 0),
    inputs JSONB NOT NULL DEFAULT '{}'::jsonb,
    completed_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
    pending_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
    intermediate_results JSONB NOT NULL DEFAULT '{}'::jsonb,
    pending_decisions JSONB NOT NULL DEFAULT '[]'::jsonb,
    confirmed_actions JSONB NOT NULL DEFAULT '[]'::jsonb,
    unconfirmed_actions JSONB NOT NULL DEFAULT '[]'::jsonb,
    checkpoint_version INTEGER NOT NULL DEFAULT 1,
    source TEXT NOT NULL,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_owner_status
    ON workflow_runs (owner_id, status, updated_at DESC);

CREATE TRIGGER trg_workflow_runs_updated_at
    BEFORE UPDATE ON workflow_runs
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 2. personal_context: revisable longitudinal profile & derived personal knowledge
CREATE TABLE IF NOT EXISTS personal_context (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    context_key TEXT NOT NULL,
    category TEXT NOT NULL,
    content JSONB NOT NULL,
    epistemic_type TEXT NOT NULL CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    supersedes_id UUID REFERENCES personal_context(id) ON DELETE SET NULL,
    validity_start TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    validity_end TIMESTAMPTZ,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_personal_context_owner_key
    ON personal_context (owner_id, context_key, verification_status, revision DESC);

CREATE TRIGGER trg_personal_context_updated_at
    BEFORE UPDATE ON personal_context
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 3. goals: owner goals with alignment & review tracking
CREATE TABLE IF NOT EXISTS goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    title TEXT NOT NULL,
    domain TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (
        status IN ('draft', 'active', 'paused', 'completed', 'abandoned')
    ),
    target_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    progress_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    epistemic_type TEXT NOT NULL DEFAULT 'user_reported' CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'verified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    supersedes_id UUID REFERENCES goals(id) ON DELETE SET NULL,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_goals_owner_status
    ON goals (owner_id, status, domain);

CREATE TRIGGER trg_goals_updated_at
    BEFORE UPDATE ON goals
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 4. observations: structured logs, observations, self-reports, inferences, hypotheses
CREATE TABLE IF NOT EXISTS observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    epistemic_type TEXT NOT NULL CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    supersedes_id UUID REFERENCES observations(id) ON DELETE SET NULL,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_observations_owner_time
    ON observations (owner_id, observed_at DESC, domain);

CREATE TRIGGER trg_observations_updated_at
    BEFORE UPDATE ON observations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 5. event_logs: historical memory of discrete events
CREATE TABLE IF NOT EXISTS event_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    event_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    epistemic_type TEXT NOT NULL DEFAULT 'observed_data' CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'verified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_event_logs_owner_time
    ON event_logs (owner_id, event_time DESC, event_type);

CREATE TRIGGER trg_event_logs_updated_at
    BEFORE UPDATE ON event_logs
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 6. state_snapshots: point-in-time state snapshots (e.g. Wheel of Life, Energy/Focus)
CREATE TABLE IF NOT EXISTS state_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    snapshot_type TEXT NOT NULL,
    snapshot_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    state_data JSONB NOT NULL,
    epistemic_type TEXT NOT NULL CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    supersedes_id UUID REFERENCES state_snapshots(id) ON DELETE SET NULL,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_state_snapshots_owner_time
    ON state_snapshots (owner_id, snapshot_type, snapshot_time DESC);

CREATE TRIGGER trg_state_snapshots_updated_at
    BEFORE UPDATE ON state_snapshots
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 7. decision_logs: decisions, rationale, options, expectations, outcomes
CREATE TABLE IF NOT EXISTS decision_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    title TEXT NOT NULL,
    context TEXT NOT NULL,
    options JSONB NOT NULL DEFAULT '[]'::jsonb,
    chosen_option TEXT NOT NULL,
    rationale TEXT NOT NULL,
    expected_outcome TEXT,
    actual_outcome TEXT,
    decided_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    epistemic_type TEXT NOT NULL DEFAULT 'user_reported' CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'verified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    supersedes_id UUID REFERENCES decision_logs(id) ON DELETE SET NULL,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_decision_logs_owner_time
    ON decision_logs (owner_id, decided_at DESC);

CREATE TRIGGER trg_decision_logs_updated_at
    BEFORE UPDATE ON decision_logs
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 8. review_results: Weekly Review v0.1 & periodic review outputs
CREATE TABLE IF NOT EXISTS review_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    review_type TEXT NOT NULL DEFAULT 'weekly_review',
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    summary TEXT NOT NULL,
    insights JSONB NOT NULL DEFAULT '[]'::jsonb,
    next_actions JSONB NOT NULL DEFAULT '[]'::jsonb,
    unfinished_items JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_data_markers JSONB NOT NULL DEFAULT '[]'::jsonb,
    epistemic_type TEXT NOT NULL DEFAULT 'ai_inference' CHECK (
        epistemic_type IN ('observed_data', 'user_reported', 'ai_inference', 'provisional_hypothesis')
    ),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('unverified', 'verified', 'outdated', 'superseded', 'disputed')
    ),
    sensitivity_level TEXT NOT NULL DEFAULT 'sensitive' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL,
    evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_review_results_owner_period
    ON review_results (owner_id, review_type, period_end DESC);

CREATE TRIGGER trg_review_results_updated_at
    BEFORE UPDATE ON review_results
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 9. feedback: experiment-first post-run owner feedback
CREATE TABLE IF NOT EXISTS feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    workflow_run_id UUID REFERENCES workflow_runs(id) ON DELETE SET NULL,
    rating INTEGER CHECK (rating IS NULL OR (rating >= 1 AND rating <= 5)),
    usefulness TEXT,
    friction_notes TEXT,
    proposed_changes JSONB NOT NULL DEFAULT '[]'::jsonb,
    sensitivity_level TEXT NOT NULL DEFAULT 'internal' CHECK (
        sensitivity_level IN ('public_safe', 'internal', 'sensitive', 'restricted')
    ),
    source TEXT NOT NULL DEFAULT 'owner_feedback',
    schema_version TEXT NOT NULL DEFAULT '0.1',
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_feedback_owner_run
    ON feedback (owner_id, workflow_run_id, created_at DESC);

CREATE TRIGGER trg_feedback_updated_at
    BEFORE UPDATE ON feedback
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 10. audit_logs: append-only access, write, denial, correction, and export audit trail
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (
        action IN ('read', 'write', 'correct', 'export', 'checkpoint', 'resume', 'denied')
    ),
    target_table TEXT NOT NULL,
    target_id UUID,
    outcome TEXT NOT NULL CHECK (outcome IN ('allowed', 'denied', 'error')),
    reason TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_owner_time
    ON audit_logs (owner_id, created_at DESC, action);
