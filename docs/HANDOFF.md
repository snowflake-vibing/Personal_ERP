# Developer Handoff
Date: 2026-12-14
Status: Current handoff; technical proposals Draft.
## Read first
AGENTS.md, README.md, docs/PRODUCT_CONSTITUTION.md, docs/OPERATIONAL_MODEL.md, docs/MEMORY_MODEL.md, docs/AI_PORTABILITY.md, docs/WORKFLOW_STANDARD.md, docs/WEEKLY_REVIEW.md, docs/TECHNICAL_ARCHITECTURE.md, docs/DECISIONS.md.
## Interaction with owner
Read docs/AI_INTERACTION_STANDARD.md. Use Vietnamese with English technical terms; explain context, offer meaningful lettered options and trade-offs, recommend with rationale, ask owner to choose when material. Handle minor reversible design details autonomously within authority; do not restart discovery. DEC-005.
## Intent
AI-powered Personal Governance System, conversation-first, GitHub-backed, AI-agnostic, workflow-driven. Owner interacts primarily through AI chat; GitHub stores governance and workflows, private DB stores personal history/state, workspace stores execution artifacts. Target Level 6 operational portability, not yet achieved.
## Approved constraints
Constitution v0.2, operational model v0.1, Weekly Review MVP direction, experiment-first and feedback after every use, owner-defined timebox (no default), GitHub maintenance after completed Weekly Review. AI may design experimental details within authority; methodology/governance/permission changes and permanent changes beyond authority require owner approval. No blanket execution authority.
## Next task
1. Connect any MCP-capable AI client to local `python -m personal_erp.mcp_server` (configure `DATABASE_URL` and least-privilege `PERSONAL_ERP_ROLE`/`PERSONAL_ERP_MAX_SENSITIVITY` locally, outside git).
2. Run a live experimental **Weekly Review v0.1** (with owner-defined timebox) and/or **Personal Reflection** using the updated conversational UX rules, then collect feedback.
3. Evaluate managed PostgreSQL (e.g., Supabase) and workspace integrations (Calendar/Tasks) after owner approval.
Ask only for material blockers, permissions, costs or governance choices. Do not provision paid/cloud resources without approval.
## Current state
Functional Memory v0.1, local MCP server, ActivityWatch summary collector, Personal Reflection v0.1, and Weekly Review v0.1 (all Draft/Experimental) verified locally on SQLite and live Docker PostgreSQL 16:
- `db/migrations/0001_functional_memory_schema.sql` & `0002_rls_and_roles.sql` (PostgreSQL 16+ DDL, 10 candidate tables, least-privilege roles & tightened `USING`/`WITH CHECK` RLS policies), verified with `db/verify_rls.sql` on Docker PostgreSQL 16 (`personal_erp_postgres`, port `5433`).
- `docker-compose.yml` & `.env.example` for local PostgreSQL dev (no secrets).
- `src/personal_erp/memory/` (`models.py`, `store.py`, `cli.py`) implementing authorized CRUD, epistemic metadata, idempotency, revision/correction, audit logs, checkpoint/resume, JSON export, Quick Block Log (`log_work_block` / `log-block`), and Daily Nutrition Check-in (`log_daily_nutrition` / `log-nutrition`).
- `src/personal_erp/collectors/activitywatch.py`: read-only local ActivityWatch aggregator with `window ∩ not-afk` interval intersection (`active_filter_applied`, `active_window_minutes`, `titles_included=False` by default) + opt-in `persist_activitywatch_summary`, verified against live local `aw-server` (`127.0.0.1:5600`) without persisting private data to git.
- `src/personal_erp/mcp_server.py`: local stdio MCP server (`MCPServer` from `mcp>=2.0`, 17 tools) wrapping memory, nutrition logging, Quick Block Log, both workflows, and read-only ActivityWatch summary.
- `docs/PERSONAL_REFLECTION.md`, `docs/WEEKLY_REVIEW.md`, `docs/DAILY_NUTRITION.md` & `src/personal_erp/workflows/` (`personal_reflection.py`, `weekly_review.py`): Draft specifications, workflow orchestrators & CLIs with owner-defined timebox, checkpoint/resume, `missing_data_markers`, and run-1 conversational UX refinements.
- `tests/` (`test_functional_memory.py`, `test_personal_reflection.py`, `test_weekly_review.py`, `test_activitywatch_and_mcp.py`): 20/20 synthetic acceptance tests passing on SQLite AND 20/20 passing on live Docker PostgreSQL 16.
- Cloud DB provisioning, live Weekly Review v0.1 run, and workspace integrations remain pending/TBD. Keep draft status and update decision log for approvals. Do not claim tests or writes succeeded without evidence.
## Privacy
Repository public. Never commit personal history, sensitive records, credentials, tokens, real database exports or secrets. Keep private data separate. Use synthetic fixtures.
