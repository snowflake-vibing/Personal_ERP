# Design Philosophy

Status: Draft

## Nguyên tắc đề xuất
- Giảm gánh nặng nhận thức thay vì tăng việc nhập liệu.
- Tôn trọng quyền kiểm soát dữ liệu của người dùng.
- Hỗ trợ thích nghi thay vì áp đặt một lối sống.
- Ưu tiên khả năng mở rộng và bảo trì dài hạn.

## TBD
Cân bằng giữa tính all-in-one và sự đơn giản; mức độ tự động hóa; nguyên tắc UX; tiêu chí đánh đổi.

## Product Discovery — định hướng vận hành
- Thứ tự ưu tiên do chủ dự án nêu: Constraint-based > Feedback-based > Value-based > State-based > Goal-based > Rule-based.
- Thứ tự ưu tiên sửa đổi giới hạn: Hierarchical Constraints > Manual Revision > Evidence-based Revision.
- Draft: phân cấp giới hạn, đề xuất sửa đổi dựa trên bằng chứng và yêu cầu chủ sở hữu phê duyệt. Số cấp, quyền ngoại lệ và thuật toán xử lý xung đột: TBD.

## Data and methodology preferences
- Tracking: Automated > Minimal > Contextual > On-demand; Comprehensive không được chọn.
- Tổ chức phương pháp: Workflow-based > Context-based; Module-based và Composable không được chọn.
- Tương tác: Workflow-driven > Conversation-driven > Event-driven.
- Draft: tối thiểu hóa nhập liệu, chỉ thu thập dữ liệu có mục đích; AI điều phối workflow dựa trên context. Quyền truy cập, thực thi, lưu trữ và tiêu chí chọn workflow: TBD.

## Context and workflow governance — Product Discovery
- Context priorities stated by owner: Verified > Versioned > Explicit > Implicit > Hierarchical.
- Workflow priorities stated by owner: Evidence-based > Standardized > Versioned > Explainable.
- Draft: phân biệt thông tin đã xác minh với suy luận AI; lưu nguồn gốc và lịch sử phiên bản context.
- Draft: AI lựa chọn workflow phù hợp, giải thích lựa chọn, thực hiện theo quy trình và đề xuất cải tiến; quyền sửa đổi và phê duyệt workflow cần xác nhận thêm.
- TBD: schema, tiêu chuẩn bằng chứng, cơ chế xác minh, quyền ngoại lệ, xử lý xung đột và phiên bản.

## Epistemology and AI intellectual role — Product Discovery
- Evidence priorities stated by owner: Scientific Evidence > Personal Empirical Evidence > Contextual Validity > Theoretical Framework > Expert Consensus.
- AI interaction role priorities stated by owner: Socratic > Analytical > Collaborative > Skeptical.
- Draft: phân biệt độ tin cậy khoa học với hiệu quả cá nhân; kết quả cá nhân không tự chứng minh quan hệ nhân quả hoặc an toàn.
- Draft: AI là đối tác tư duy, hỗ trợ phát triển năng lực nhận thức; ưu tiên câu hỏi Socratic khi phù hợp, trả lời trực tiếp khi nhiệm vụ yêu cầu.
- TBD: tiêu chuẩn đánh giá bằng chứng, xử lý xung đột giữa các nguồn, điều kiện lựa chọn phong cách tương tác.

## Trust by design — Draft
- Success priorities stated by owner: System Trust > Decision Quality > Self-understanding > Methodological Effectiveness > Life Stability.
- Draft: tạo dựng niềm tin bằng khả năng xác minh context, nguồn workflow, lịch sử phiên bản, giải thích, phê duyệt, truy xuất nguồn dữ liệu, feedback và biểu đạt bất định.
- TBD: tiêu chuẩn kiểm chứng, đo lường độ tin cậy, xử lý lỗi và giới hạn phụ thuộc AI.
