-- Functional Memory v0.1 — Non-Superuser App Login Role (Draft)
-- Ensures runtime connections cannot bypass Row-Level Security (NOSUPERUSER, NOBYPASSRLS).

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'erp_app') THEN
        CREATE ROLE erp_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD 'local_app_change_me';
    END IF;
END
$$;

GRANT erp_owner TO erp_app;
