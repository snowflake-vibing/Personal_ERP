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
1. **5–7 day Usage-First Freeze:** Do not add new workflows/features yet. Use `Daily Nutrition Check-in` (`memory_log_nutrition`) + `ActivityWatch` (`window ∩ not-afk`) + regular local backups (`cli.py backup`), then run the next `Weekly Review v0.1` (including Wheel of Life at weekly cadence) and optionally validate cross-AI handoff in Codex.
2. Re-evaluate workflow refactoring, managed PostgreSQL (e.g., Supabase), and workspace integrations (Calendar/Tasks) after real 1-week feedback.
Ask only for material blockers, permissions, costs or governance choices. Do not provision paid/cloud resources without approval.
## Current state
Functional Memory v0.1, local MCP server, ActivityWatch summary collector, Personal Reflection v0.1, Weekly Review v0.1, and Daily Nutrition v0.1 (all Draft/Experimental) verified locally on SQLite and live Docker PostgreSQL 16:
- `db/migrations/0001_functional_memory_schema.sql`, `0002_rls_and_roles.sql`, & `0003_app_login_role.sql` (PostgreSQL 16+ DDL, 10 candidate tables, least-privilege roles, tightened RLS policies, and non-superuser `erp_app` login role enforcing DB-level RLS), verified with `db/verify_rls.sql` and live `erp_app` checks on Docker PostgreSQL 16 (`personal_erp_postgres`, port `5433`).
- `docker-compose.yml` & `.env.example` for local PostgreSQL dev (no secrets).
- `src/personal_erp/memory/` (`models.py`, `store.py`, `cli.py`) implementing authorized CRUD, epistemic metadata, idempotency, revision/correction, audit logs, checkpoint/resume, JSON export, outside-repo JSON backup (`cli.py backup`), Quick Block Log (`log_work_block` / `log-block`), and Daily Nutrition Check-in (`log_daily_nutrition` / `log-nutrition`).
- `src/personal_erp/collectors/activitywatch.py`: read-only local ActivityWatch aggregator with `window ∩ not-afk` interval intersection (`active_filter_applied`, `active_window_minutes`, `titles_included=False` by default) + opt-in `persist_activitywatch_summary`, verified against live local `aw-server` (`127.0.0.1:5600`) without persisting private data to git.
- `src/personal_erp/mcp_server.py`: local stdio MCP server (`MCPServer` from `mcp>=2.0`, 17 tools) wrapping memory, nutrition logging, Quick Block Log, both workflows, and read-only ActivityWatch summary; local Antigravity and Codex configs point to non-superuser `erp_app`.
- `docs/PERSONAL_REFLECTION.md`, `docs/WEEKLY_REVIEW.md`, `docs/DAILY_NUTRITION.md` & `src/personal_erp/workflows/` (`personal_reflection.py`, `weekly_review.py`): Draft specifications, workflow orchestrators & CLIs with owner-defined timebox, checkpoint/resume, `missing_data_markers`, and run-1 conversational UX refinements.
- `tests/` (`test_functional_memory.py`, `test_personal_reflection.py`, `test_weekly_review.py`, `test_activitywatch_and_mcp.py`): 21/21 synthetic acceptance tests passing on SQLite AND 21/21 passing on live Docker PostgreSQL 16.
- Initial local owner experimental runs completed (Personal Reflection, Weekly Review, Daily Nutrition) and local outside-repo backup verified. Cloud DB provisioning and workspace integrations remain pending/TBD. Keep draft status and update decision log for approvals. Do not claim tests or writes succeeded without evidence.
## Privacy
Repository public. Never commit personal history, sensitive records, credentials, tokens, real database exports or secrets. Keep private data separate. Use synthetic fixtures.
