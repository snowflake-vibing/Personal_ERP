-- Transactional synthetic verification of PostgreSQL schema, least-privilege roles, RLS, triggers, and idempotency.
-- Runs inside BEGIN ... ROLLBACK so no test data remains in the database.

BEGIN;

-- 1 & 2. Verify all 10 tables exist with RLS enabled and all 3 roles exist
DO $$
DECLARE
    tbl TEXT;
    expected_tables TEXT[] := ARRAY[
        'workflow_runs', 'personal_context', 'goals', 'observations',
        'event_logs', 'state_snapshots', 'decision_logs', 'review_results',
        'feedback', 'audit_logs'
    ];
    rls_enabled BOOLEAN;
    role_name TEXT;
    expected_roles TEXT[] := ARRAY['erp_reader', 'erp_writer', 'erp_owner'];
    role_exists BOOLEAN;
BEGIN
    FOREACH tbl IN ARRAY expected_tables LOOP
        SELECT c.relrowsecurity
        INTO rls_enabled
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relname = tbl AND c.relkind = 'r';

        IF rls_enabled IS DISTINCT FROM TRUE THEN
            RAISE EXCEPTION 'Table % missing or RLS not enabled (relrowsecurity=%)', tbl, rls_enabled;
        END IF;
    END LOOP;

    FOREACH role_name IN ARRAY expected_roles LOOP
        SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname = role_name) INTO role_exists;
        IF NOT role_exists THEN
            RAISE EXCEPTION 'Expected role % does not exist', role_name;
        END IF;
    END LOOP;
END
$$;

-- 3. Seed synthetic observations for two owners across sensitivity levels (as superuser/owner)
INSERT INTO observations (owner_id, domain, summary, epistemic_type, sensitivity_level, source)
VALUES
    ('rls-owner-a', 'focus', 'Synthetic internal A', 'observed_data', 'internal', 'verify_rls'),
    ('rls-owner-a', 'health', 'Synthetic sensitive A', 'user_reported', 'sensitive', 'verify_rls'),
    ('rls-owner-a', 'finance', 'Synthetic restricted A', 'user_reported', 'restricted', 'verify_rls'),
    ('rls-owner-b', 'focus', 'Synthetic internal B', 'observed_data', 'internal', 'verify_rls');

-- Switch to erp_reader and verify owner + sensitivity isolation + write denial
SET LOCAL ROLE erp_reader;

DO $$
DECLARE
    cnt INTEGER;
    failed BOOLEAN;
BEGIN
    PERFORM set_config('app.current_owner_id', 'rls-owner-a', true);
    PERFORM set_config('app.max_sensitivity', 'internal', true);

    SELECT COUNT(*) INTO cnt FROM observations;
    IF cnt <> 1 THEN
        RAISE EXCEPTION 'erp_reader (internal) expected 1 observation, got %', cnt;
    END IF;

    PERFORM set_config('app.max_sensitivity', 'sensitive', true);
    SELECT COUNT(*) INTO cnt FROM observations;
    IF cnt <> 2 THEN
        RAISE EXCEPTION 'erp_reader (sensitive) expected 2 observations, got %', cnt;
    END IF;

    -- erp_reader cannot INSERT
    failed := FALSE;
    BEGIN
        INSERT INTO observations (owner_id, domain, summary, epistemic_type, sensitivity_level, source)
        VALUES ('rls-owner-a', 'focus', 'Reader write attempt', 'user_reported', 'internal', 'verify_rls');
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'erp_reader INSERT unexpectedly succeeded';
    END IF;
END
$$;

RESET ROLE;

-- 4. Switch to erp_writer and verify RLS WITH CHECK + append-only event_logs/audit_logs
SET LOCAL ROLE erp_writer;

DO $$
DECLARE
    failed BOOLEAN;
    obs_id UUID;
    ts_before TIMESTAMPTZ;
    ts_after TIMESTAMPTZ;
    ev_id UUID;
    au_id UUID;
BEGIN
    PERFORM set_config('app.current_owner_id', 'rls-owner-a', true);
    PERFORM set_config('app.max_sensitivity', 'internal', true);

    -- Allowed internal insert for rls-owner-a (backdated updated_at to verify trigger inside single txn)
    INSERT INTO observations (owner_id, domain, summary, epistemic_type, sensitivity_level, source, updated_at)
    VALUES ('rls-owner-a', 'focus', 'Writer allowed internal', 'observed_data', 'internal', 'verify_rls', NOW() - INTERVAL '5 seconds')
    RETURNING id, updated_at INTO obs_id, ts_before;

    -- Cross-owner insert denied by RLS WITH CHECK
    failed := FALSE;
    BEGIN
        INSERT INTO observations (owner_id, domain, summary, epistemic_type, sensitivity_level, source)
        VALUES ('rls-owner-b', 'focus', 'Cross-owner write', 'observed_data', 'internal', 'verify_rls');
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'Cross-owner INSERT by erp_writer unexpectedly succeeded';
    END IF;

    -- Over-clearance sensitivity insert denied by RLS WITH CHECK
    failed := FALSE;
    BEGIN
        INSERT INTO observations (owner_id, domain, summary, epistemic_type, sensitivity_level, source)
        VALUES ('rls-owner-a', 'health', 'Over-clearance write', 'user_reported', 'sensitive', 'verify_rls');
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'Over-clearance sensitivity INSERT by erp_writer unexpectedly succeeded';
    END IF;

    -- event_logs & audit_logs allow INSERT, deny UPDATE and DELETE
    INSERT INTO event_logs (owner_id, event_type, source)
    VALUES ('rls-owner-a', 'verify_event', 'verify_rls')
    RETURNING id INTO ev_id;

    failed := FALSE;
    BEGIN
        UPDATE event_logs SET event_type = 'tampered' WHERE id = ev_id;
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'UPDATE on event_logs by erp_writer unexpectedly succeeded';
    END IF;

    failed := FALSE;
    BEGIN
        DELETE FROM event_logs WHERE id = ev_id;
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'DELETE on event_logs by erp_writer unexpectedly succeeded';
    END IF;

    INSERT INTO audit_logs (owner_id, actor_id, action, target_table, outcome)
    VALUES ('rls-owner-a', 'verify_writer', 'write', 'event_logs', 'allowed')
    RETURNING id INTO au_id;

    failed := FALSE;
    BEGIN
        UPDATE audit_logs SET outcome = 'denied' WHERE id = au_id;
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'UPDATE on audit_logs by erp_writer unexpectedly succeeded';
    END IF;

    failed := FALSE;
    BEGIN
        DELETE FROM audit_logs WHERE id = au_id;
    EXCEPTION WHEN insufficient_privilege THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'DELETE on audit_logs by erp_writer unexpectedly succeeded';
    END IF;

    -- 5. Idempotency constraint on event_logs: duplicate non-null fails; multiple NULLs succeed
    INSERT INTO event_logs (owner_id, event_type, source, idempotency_key)
    VALUES ('rls-owner-a', 'idemp_test', 'verify_rls', 'key-1');

    failed := FALSE;
    BEGIN
        INSERT INTO event_logs (owner_id, event_type, source, idempotency_key)
        VALUES ('rls-owner-a', 'idemp_test', 'verify_rls', 'key-1');
    EXCEPTION WHEN unique_violation THEN
        failed := TRUE;
    END;
    IF NOT failed THEN
        RAISE EXCEPTION 'Duplicate idempotency_key in event_logs unexpectedly succeeded';
    END IF;

    INSERT INTO event_logs (owner_id, event_type, source, idempotency_key)
    VALUES ('rls-owner-a', 'null_idemp_1', 'verify_rls', NULL);
    INSERT INTO event_logs (owner_id, event_type, source, idempotency_key)
    VALUES ('rls-owner-a', 'null_idemp_2', 'verify_rls', NULL);

    -- 6. set_updated_at() trigger advances updated_at on UPDATE
    PERFORM pg_sleep(0.02);
    UPDATE observations SET summary = 'Writer allowed internal updated' WHERE id = obs_id
    RETURNING updated_at INTO ts_after;
    IF NOT (ts_after > ts_before) THEN
        RAISE EXCEPTION 'set_updated_at() trigger did not advance updated_at (% <= %)', ts_after, ts_before;
    END IF;
END
$$;

RESET ROLE;

ROLLBACK;
