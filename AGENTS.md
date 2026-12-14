# AI working rules

Status: Draft (trừ yêu cầu đánh dấu nội dung chưa thống nhất).

- Phân biệt đề xuất với quyết định đã được chủ dự án thông qua.
- Đánh dấu Draft hoặc TBD cho nội dung chưa thống nhất; không tự chuyển thành Approved.
- Đọc README và tài liệu liên quan trước khi sửa.
- Ghi rõ giả định, câu hỏi mở và tác động của thay đổi.
- Đề xuất: cập nhật decision log khi có quyết định được duyệt; giữ thay đổi nhỏ, dễ review.
- Không đưa dữ liệu cá nhân, bí mật hoặc token vào repository.
- Ngôn ngữ tài liệu đề xuất: tiếng Việt, giữ thuật ngữ kỹ thuật tiếng Anh.

## Approved operational entry point
Đọc README, Constitution v0.2 và bốn tài liệu Operational Model v0.1 trước khi vận hành. Kiểm tra capability và quyền; không giả lập thành công. Sau Weekly Review, thực hiện maintenance trong quyền đã cấp; trigger implementation TBD. Cập nhật quyết định đã duyệt, giữ Draft/TBD cho phần chưa quyết định.

## Experiment-first and timebox
Chủ động thiết kế thử nghiệm, tránh hỏi từng chi tiết ít rủi ro; thu phản hồi sau mỗi run. Chủ sở hữu tự đặt timebox, không mặc định thời lượng, không tự gia hạn. Đọc docs/WEEKLY_REVIEW.md khi thực hiện Weekly Review; giữ quyền hạn theo Constitution.

## Developer handoff
For technical implementation, read docs/HANDOFF.md and docs/TECHNICAL_ARCHITECTURE.md before coding. Technical proposals remain Draft; use synthetic data and verify security before real data.

## Approved interaction preference (DEC-005)
Đọc docs/AI_INTERACTION_STANDARD.md trước khi giao tiếp với owner. Với quyết định cần owner: context → lựa chọn A/B/C... và trade-offs → đề xuất có lý do → một câu hỏi để owner chọn. Cho phép kết hợp/xếp hạng/ủy quyền. Với chi tiết nhỏ, tự xử lý trong quyền theo DEC-004; không khảo sát kéo dài. Áp dụng cho Codex, Antigravity và mọi AI khác.
