# AI Portability Standard
Version: 0.1 | Status: Approved | Target: Level 6 — Operational Portability
## Levels
1 Knowledge; 2 Context; 3 Workflow; 4 State; 5 Session; 6 Operational. Mục tiêu Level 6, chưa kiểm chứng.
## Portable Operational Protocol
Bootstrap, system/capability discovery, governance loading, context retrieval, execution, state persistence, recovery, tool access, audit/error handling. Không bắt buộc là dịch vụ riêng.
## Bootstrap
Đọc AGENTS.md; xác định Constitution/standards; kiểm tra truy cập GitHub, database, workspace và quyền; truy xuất trạng thái/context cần thiết; kiểm tra workflow đang chạy; bắt đầu hoặc tiếp tục. Thiếu khả năng phải thông báo.
## Session and handover
Checkpoint ứng viên (Draft): run ID, workflow version, status, completed/pending steps, inputs, intermediate results, pending decisions, confirmed/unconfirmed actions, last updated. AI tiếp quản đọc trạng thái mới nhất, kiểm tra phiên bản, hành động đã hoàn thành, quyết định chờ, quyền và tiếp tục checkpoint hợp lệ. Tránh lặp hành động gây hậu quả.
## Interoperability
AI-agnostic instructions, standardized data, explicit workflows, persistent state, capability-aware execution, provider-independent references, version compatibility, permission management, auditability. Phát hiện trạng thái lỗi thời và xung đột ghi; không mặc định last-write-wins.
## Graceful degradation
Thông báo thiếu công cụ, tiếp tục phần khả thi, không giả lập thành công, bảo tồn trạng thái.
## Proposed acceptance (Draft)
Ít nhất hai AI khởi động từ cùng tài sản, hiểu context/state, chạy workflow tương thích, tiếp tục workflow dở, đọc/ghi database và workspace đúng quyền, bảo tồn lịch sử và tránh lặp hành động.
## TBD
Providers, connectors, authentication, capability representation, concurrency, checkpoint format, compatibility testing, provider limitations.
