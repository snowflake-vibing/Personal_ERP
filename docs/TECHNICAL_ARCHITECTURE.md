# Technical Architecture v0.1
Status: Draft — candidate design, not deployed.
## Architecture
Conversation-first replaceable AI → portable operational protocol → GitHub (governance), private database (personal memory), federated workspace (execution). Automation is a later logical layer. No dedicated UI required.
## Candidate stack
Supabase managed PostgreSQL (local development optional), MCP/REST interfaces, OAuth/scoped credentials; Google Calendar, Tasks, Drive and n8n are later candidates, not approved provider commitments. AI clients must independently support tools and permissions. Never expose service-role keys or personal records in public GitHub.
## Functional Memory MVP
Candidate tables: personal_context, observations, event_logs, state_snapshots, decision_logs, goals, workflow_runs, review_results, feedback, audit_logs. Preserve approved memory model including revisable longitudinal profile and checkpoints. Candidate metadata: id, owner_id, created_at, updated_at, source, verification_status, sensitivity_level, schema_version; distinguish fact, self-report, inference, hypothesis; include provenance, event time, revision and idempotency where appropriate.
## Implementation sequence
1. Inspect repo and current capabilities; choose local development or managed project with owner approval for cloud resources/costs.
2. Design versioned SQL migrations, constraints, foreign keys, indexes, least-privilege roles and RLS; test isolation and backup/export. No real personal data until access controls verified.
3. Implement narrow read/write interface, audit and checkpoint recovery; test with synthetic data.
4. Run Weekly Review v0.1, collect feedback, consolidate authorized records and perform repository maintenance after completion.
5. Workspace integration, automation, cross-AI validation later.
## Acceptance candidates
Authorized CRUD, unauthorized access denied, source/verification preserved, duplicate retry safe, correction and export tested, workflow checkpoint resumes, no secrets in repository. Exact criteria TBD.

## Implementation status (Draft — v0.1 prototype)
- PostgreSQL 16+ schema & RLS migrations drafted in `db/migrations/0001_functional_memory_schema.sql`, `db/migrations/0002_rls_and_roles.sql`, and `db/migrations/0003_app_login_role.sql` (non-superuser `erp_app` login role so DB-level RLS is enforced at runtime), with local `docker-compose.yml` (default host port `5433` to avoid host port `5432` conflicts) and `.env.example`.
- Transactional RLS & least-privilege verification script `db/verify_rls.sql` verified against live Docker PostgreSQL 16 (`erp_reader` / `erp_writer` isolation, `WITH CHECK` sensitivity ceiling, append-only `event_logs`/`audit_logs`, idempotency unique index, `set_updated_at()` trigger), and `erp_app` verified live with `NOSUPERUSER NOBYPASSRLS`.
- Narrow Python interface & CLI implemented in `src/personal_erp/memory/` (SQLAlchemy 2.0 + Pydantic + optional `psycopg[binary]`), enforcing owner isolation, scope/role checks, sensitivity ceilings, idempotency, revision chains, audit logging, checkpoint/resume, JSON export, safe outside-repo backup (`cli.py backup`), Quick Block Log (`log_work_block` / `log-block`), and Daily Nutrition Check-in (`log_daily_nutrition` / `log-nutrition`).
- Local MCP server (`src/personal_erp/mcp_server.py`, `mcp>=2.0` `MCPServer` over stdio) wraps `MemoryStore` (including `memory_log_nutrition`), `PersonalReflectionSession`, `WeeklyReviewSession`, and read-only ActivityWatch summary (17 tools total). Configured via env vars (`DATABASE_URL` using `erp_app`, `PERSONAL_ERP_OWNER_ID`, `PERSONAL_ERP_ROLE`, `PERSONAL_ERP_MAX_SENSITIVITY`; defaults to least-privilege `writer` / `internal`; no secrets in repo).
- Privacy-preserving ActivityWatch collector (`src/personal_erp/collectors/activitywatch.py`): read-only local aggregation with `window ∩ not-afk` interval intersection (`active_window_minutes`, `active_filter_applied`, `active_minutes`, `afk_minutes`, `top_apps`) and window titles stripped by default (`include_titles=False`), plus explicit opt-in snapshot persistence (`persist_activitywatch_summary`).
- Experimental workflow orchestrators (`src/personal_erp/workflows/personal_reflection.py` and `weekly_review.py`): enforce owner-defined timebox, sensitivity clearance, checkpoint/resume, `missing_data_markers`, and post-run feedback.
- Synthetic acceptance suites (`tests/test_functional_memory.py`, `tests/test_personal_reflection.py`, `tests/test_weekly_review.py`, `tests/test_activitywatch_and_mcp.py`) verified 21/21 tests passing on SQLite AND 21/21 tests passing on live Docker PostgreSQL 16.
- Managed cloud project (e.g., Supabase), production credentials, and workspace integrations (Google Calendar/Tasks/Drive) remain unprovisioned/pending (cloud provisioning requires owner approval). Entering 5–7 day Usage-First Freeze before adding new features. Stack and schema remain Draft.
