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
No database, migrations, cloud project, credentials or integration have been created or tested as of handoff. Supabase plugin was discovered but not connected. Stack and schema remain Draft.
