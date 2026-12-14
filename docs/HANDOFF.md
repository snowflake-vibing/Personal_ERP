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
Continue Functional Memory v0.1 in Codex or Antigravity. Inspect repo, design minimal PostgreSQL schema/migrations and test locally with synthetic data if available; establish secure AI-access interface. Supabase is a candidate (cloud or local dev), not a required connected plugin. Ask only for material blockers, permissions, costs or governance choices. Do not provision paid/cloud resources without approval.
## Current state
Documentation only; no implemented DB, migrations, backend, automation or workspace integration. Technical architecture and schema candidates in TECHNICAL_ARCHITECTURE.md. Keep draft status and update decision log for approvals. Do not claim tests or writes succeeded without evidence.
## Privacy
Repository public. Never commit personal history, sensitive records, credentials, tokens, real database exports or secrets. Keep private data separate. Use synthetic fixtures.
