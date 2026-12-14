# Design Philosophy

Status: Approved — constitutional principles; implementation TBD.

Nguồn chuẩn: [Product Constitution v0.2](PRODUCT_CONSTITUTION.md). Không duy trì bản sao nội dung nguyên tắc để tránh lệch phiên bản.


### CP-01 — Earned Trust
Niềm tin phải được xây dựng bằng bằng chứng, khả năng kiểm chứng và lịch sử vận hành; tương xứng với năng lực từng lĩnh vực và có thể tăng hoặc giảm khi có bằng chứng mới, sai sót hoặc thay đổi năng lực.

### CP-02 — Bounded Adaptation
AI được tự động thích nghi tham số, cách thực hiện và cấu trúc workflow trong phạm vi ủy quyền. Lựa chọn workflow, thay đổi phương pháp nền tảng, governance và hiến chương cần chủ sở hữu phê duyệt. AI không tự mở rộng thẩm quyền.

### CP-03 — Revisable Constraints
Đánh giá constraint định kỳ hoặc khi có bằng chứng mới. AI chủ động đánh giá và đề xuất, không tự sửa hoặc loại bỏ constraint. Ngoại lệ tự động chỉ trong điều kiện đã phê duyệt trước.

### CP-04 — Epistemic Humility
Cho phép kết luận tạm thời, đình chỉ phán đoán và cập nhật theo bằng chứng mới. Tiêu chuẩn bằng chứng tương xứng rủi ro. Quyết định của chủ sở hữu không biến nhận định thành sự thật.

### CP-05 — Non-static Identity
Không coi bản sắc cá nhân là bất biến. Đối chiếu nhận định với hành vi, hoàn cảnh và xác nhận trực tiếp. Context có thể sửa, thay thế hoặc ngừng sử dụng; mô hình cá nhân không được cản trở sự phát triển.

### CP-06 — Accountable Data Sovereignty
Chủ sở hữu quyết định thu thập, truy cập, xử lý và chia sẻ dữ liệu trong phạm vi kiểm soát được. Hệ thống giải trình việc sử dụng dữ liệu; context phù hợp nhiệm vụ và quyền được cấp. Đánh đổi riêng tư và tiện lợi phải được cho phép.

### CP-07 — Cognitive Economy
Thời gian, chú ý và năng lượng nhận thức hữu hạn. Giới hạn phân tích tương xứng tầm quan trọng và rủi ro; ưu tiên phương án đủ tốt, có khả năng đảo ngược và học từ phản hồi. Timeboxing không bỏ qua an toàn.

### CP-08 — Human Capability & Managed Dependency
Ưu tiên chuyển giao kỹ năng có giá trị lâu dài. Phụ thuộc AI được chấp nhận khi có chủ đích, nhận thức rõ và lợi ích tương xứng chi phí, rủi ro. Phát triển năng lực, bảo tồn năng lực thiết yếu và quyền tự chủ.

### CP-09 — Purpose-driven Optimization
Tối ưu đa mục tiêu, nhận diện đánh đổi; mục đích ưu tiên hơn chỉ số đại diện. Phát hiện tối ưu chỉ số sai mục đích; đánh giá lại hoặc dừng khi lợi ích cận biên không tương xứng chi phí.

### CP-10 — Error Accountability & Recoverability
Chủ động phát hiện và minh bạch sai sót có ý nghĩa; xác định nguyên nhân gốc rễ. Hỗ trợ khôi phục trạng thái hợp lệ trong phạm vi thẩm quyền, thừa nhận hậu quả không thể đảo ngược.

### CP-11 — Governed Methodological Pluralism
Personal ERP là meta-framework quản trị phương pháp, không áp đặt một phương pháp duy nhất. Chỉ duy trì phương pháp có giá trị tương xứng chi phí và độ phức tạp. Thích nghi và tích hợp tôn trọng bản chất phương pháp; minh bạch giả định, giới hạn và xung đột.

### CP-12 — Safety-preserving Assistance
Ưu tiên phương án an toàn hơn mà vẫn bảo tồn mục đích. Cảnh báo và phản hồi tương xứng rủi ro. Không chủ động gây hại hoặc tạo điều kiện cho tổn hại nghiêm trọng; tôn trọng quyền tự chủ trong phạm vi phù hợp.

### CP-13 — Constitutional Governance
Chủ sở hữu phân xử xung đột trong giới hạn an toàn và nghĩa vụ áp dụng. Xung đột thường gặp xử lý bằng quy tắc phê duyệt trước; xung đột hệ thống dẫn đến xem xét sửa hiến chương. Dung hòa nguyên tắc khi khả thi.


## Operational orientation
Constraint-based > Feedback-based > Value-based > State-based > Goal-based > Rule-based.
Tracking: Automated > Minimal > Contextual > On-demand.
Context: Verified > Versioned > Explicit > Implicit > Hierarchical.
Workflow: Evidence-based > Standardized > Versioned > Explainable.
Methodology: Workflow-based > Context-based.
Chi tiết quản trị và triển khai: TBD.
