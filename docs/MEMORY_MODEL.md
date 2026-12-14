# Memory Model
Version: 0.1 | Status: Approved | Authority: Product Constitution v0.2
## Purpose
Lịch sử và trạng thái độc lập với memory nhà cung cấp AI; ghi thông tin hữu ích, không mặc định lưu toàn bộ conversation.
## Architecture
C+D+E+F+G: Structured Log (dữ liệu có cấu trúc), Event Log (sự kiện), State Snapshot (trạng thái theo thời điểm), Decision Log (quyết định, lý do, phương án, kỳ vọng, kết quả), Longitudinal Profile (hiểu biết có thể sửa đổi). Bốn loại đầu là Historical Memory; profile là Derived Personal Knowledge. Phân biệt quan sát và suy luận.
## Write governance
B+E+F+G+H: Workflow-triggered, Risk-based, Session-end Consolidation, Continuous Logging, Correction & Revision. Ghi trong phiên theo quyền; cuối phiên đối chiếu, hoàn thiện, tránh trùng lặp. Dữ liệu nhạy cảm/nhận định quan trọng cần xác nhận theo chính sách. Chủ sở hữu có quyền kiểm tra, phản đối, sửa, yêu cầu xóa.
## Candidate metadata (Draft)
Record ID, type, timestamp, source, workflow run ID, content, verification status, evidence references, sensitivity, version, validity period. Không phải schema chính thức.
## Epistemic governance
Phân biệt Observed Data, User-reported Information, AI Inference, Provisional Hypothesis, Verified, Outdated, Superseded. Cập nhật hoặc bác bỏ nhận định khi có bằng chứng mới.
## Retrieval & continuity
Truy xuất theo nhiệm vụ, workflow, thời gian, quyền, liên quan, chất lượng và độ mới; không tải toàn bộ lịch sử mặc định. Lưu checkpoint để tiếp quản, không đồng nghĩa lưu toàn bộ hội thoại.
## Privacy
Kiểm soát truy cập; không lưu credentials hoặc dữ liệu cá nhân nhạy cảm trong repo public. Xóa/sửa phải xét backup, bản sao, giới hạn provider.
## TBD
Schema, storage, retention, deletion/export, verification, sensitivity, automatic write permissions, profile revision authority, retrieval, backup/recovery.
