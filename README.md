# Personal_ERP

**Phase: Experimental prototype — local validation** · **Constitution v0.2: Approved**

AI-powered Personal Governance System hỗ trợ năng lực tự quản trị cá nhân. Core assets: Context, Data, Methodology, Workflow. App riêng không bắt buộc. MVP direction: Weekly Review (Approved); scope và công nghệ: TBD.

## Tài liệu
- [Product Constitution](docs/PRODUCT_CONSTITUTION.md)
- [Discovery record](docs/DISCOVERY_RECORD.md)
- [Vision](docs/VISION.md)
- [Philosophy](docs/PHILOSOPHY.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Roadmap](docs/ROADMAP.md)
- [Decision log](docs/DECISIONS.md)
- [AI working rules](AGENTS.md)
- [AI Interaction Standard](docs/AI_INTERACTION_STANDARD.md) — owner-preferred communication across AI clients.

Draft: chưa duyệt; TBD: chưa xác định; Approved: chủ sở hữu xác nhận; Superseded: đã thay thế.
Repository public: không lưu dữ liệu cá nhân nhạy cảm hoặc thông tin xác thực.

## Operational Model v0.1 — Approved
- [Operational Model](docs/OPERATIONAL_MODEL.md)
- [Memory Model](docs/MEMORY_MODEL.md)
- [AI Portability](docs/AI_PORTABILITY.md)
- [Workflow Standard](docs/WORKFLOW_STANDARD.md)

## Experimental MVP
- [Weekly Review v0.1](docs/WEEKLY_REVIEW.md) — Draft experimental baseline (`src/personal_erp/workflows/weekly_review.py`); owner-defined timebox.
- [Personal Reflection v0.1](docs/PERSONAL_REFLECTION.md) — Draft experimental baseline (`src/personal_erp/workflows/personal_reflection.py`); owner-defined timebox.
- [Daily Nutrition Check-in v0.1](docs/DAILY_NUTRITION.md) — Draft experimental baseline (`memory_log_nutrition` / `log-nutrition`).
- Development: Experiment-first, feedback after each run.

## Technical handoff
- [Developer handoff](docs/HANDOFF.md) — start here for Codex or Antigravity.
- [Technical architecture](docs/TECHNICAL_ARCHITECTURE.md) — Draft, Functional Memory v0.1, local MCP server (`src/personal_erp/mcp_server.py`), and ActivityWatch summary collector (`src/personal_erp/collectors/activitywatch.py`).
