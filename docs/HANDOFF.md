# Developer Handoff
Date: 2026-12-14
Status: Current handoff; technical proposals Draft.
## Read first
AGENTS.md, README.md, docs/PRODUCT_CONSTITUTION.md, docs/OPERATIONAL_MODEL.md, docs/MEMORY_MODEL.md, docs/AI_PORTABILITY.md, docs/WORKFLOW_STANDARD.md, docs/WEEKLY_REVIEW.md, docs/TECHNICAL_ARCHITECTURE.md, docs/DECISIONS.md.
## Intent
AI-powered Personal Governance System, conversation-first, GitHub-backed, AI-agnostic, workflow-driven. Owner interacts primarily through AI chat; GitHub stores governance and workflows, private DB stores personal history/state, workspace stores execution artifacts. Target Level 6 operational portability, not yet achieved.
## Approved constraints
Constitution v0.2, operational model v0.1, Weekly Review MVP direction, experiment-first and feedback after every use, owner-defined timebox (no default), GitHub maintenance after completed Weekly Review. AI may design experimental details within authority; methodology/governance/permission changes and permanent changes beyond authority require owner approval. No blanket execution authority.
## Next task
1. Start local PostgreSQL via `docker compose up -d` (once Docker Desktop is running) or provision a managed database with owner approval, and verify `db/migrations/` + RLS policies against live PostgreSQL.
2. Run an experimental Weekly Review v0.1 session using `personal_erp.memory` (with owner-defined timebox) and collect feedback.
3. Evaluate MCP/REST exposure for cross-AI portability (Level 6 target) based on feedback.
Ask only for material blockers, permissions, costs or governance choices. Do not provision paid/cloud resources without approval.
## Current state
Functional Memory v0.1 (Draft/Experimental) prototype implemented:
- `db/migrations/0001_functional_memory_schema.sql` & `0002_rls_and_roles.sql` (PostgreSQL 16+ DDL, 10 candidate tables, least-privilege roles & RLS policies).
- `docker-compose.yml` & `.env.example` for local PostgreSQL dev.
- `src/personal_erp/memory/` (`models.py`, `store.py`, `cli.py`) implementing authorized CRUD, epistemic metadata, idempotency, revision/correction, audit logs, checkpoint/resume, and JSON export.
- `tests/test_functional_memory.py`: 7/7 synthetic acceptance tests passing locally on SQLite. Live PostgreSQL/RLS execution and cloud/workspace integrations are not yet tested. Keep draft status and update decision log for approvals. Do not claim tests or writes succeeded without evidence.
## Privacy
Repository public. Never commit personal history, sensitive records, credentials, tokens, real database exports or secrets. Keep private data separate. Use synthetic fixtures.
