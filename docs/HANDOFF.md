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
1. Run an experimental Weekly Review v0.1 or Personal Reflection v0.1 session against local PostgreSQL 16 (with owner-defined timebox) and collect feedback.
2. Evaluate MCP/REST exposure for cross-AI portability (Level 6 target) and managed PostgreSQL (e.g., Supabase) based on feedback.
Ask only for material blockers, permissions, costs or governance choices. Do not provision paid/cloud resources without approval.
## Current state
Functional Memory v0.1 and Personal Reflection v0.1 (Draft/Experimental) verified locally on SQLite and live Docker PostgreSQL 16:
- `db/migrations/0001_functional_memory_schema.sql` & `0002_rls_and_roles.sql` (PostgreSQL 16+ DDL, 10 candidate tables, least-privilege roles & tightened `USING`/`WITH CHECK` RLS policies), verified with `db/verify_rls.sql` on Docker PostgreSQL 16 (`personal_erp_postgres`, port `5433`).
- `docker-compose.yml` & `.env.example` for local PostgreSQL dev (no secrets).
- `src/personal_erp/memory/` (`models.py`, `store.py`, `cli.py`) with `Uuid(as_uuid=False)` and `psycopg[binary]` support, implementing authorized CRUD, epistemic metadata, idempotency, revision/correction, audit logs, checkpoint/resume, and JSON export.
- `docs/PERSONAL_REFLECTION.md` & `src/personal_erp/workflows/personal_reflection.py` (Draft): `PersonalReflectionSession` and CLI implementing Gibbs' cycle baseline, owner-defined timebox enforcement, checkpoint/resume, epistemic separation, default `sensitive` clearance, explicit profile-update approval, and post-run feedback.
- `tests/test_functional_memory.py` & `tests/test_personal_reflection.py`: 12/12 synthetic acceptance tests passing on SQLite AND 12/12 passing on live Docker PostgreSQL 16; CLI smoke tests verified.
- Cloud DB provisioning, live owner experimental runs, and workspace integrations remain pending/TBD. Keep draft status and update decision log for approvals. Do not claim tests or writes succeeded without evidence.
## Privacy
Repository public. Never commit personal history, sensitive records, credentials, tokens, real database exports or secrets. Keep private data separate. Use synthetic fixtures.
