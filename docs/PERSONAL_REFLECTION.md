# Personal Reflection v0.1

Status: Draft — Experimental baseline; workflow candidate in [Workflow Standard](WORKFLOW_STANDARD.md) (not yet formally approved).

## Metadata
- `id`: `personal_reflection`
- `version`: `0.1`
- `status`: `Draft`
- `authority`: [Product Constitution v0.2](PRODUCT_CONSTITUTION.md), [Workflow Standard v0.1](WORKFLOW_STANDARD.md), [Memory Model v0.1](MEMORY_MODEL.md)

## Purpose
Hỗ trợ **Self-understanding**, **Emotional Reflection**, **Pattern Recognition**, **Alignment Check** (đối chiếu giá trị, mục tiêu và hành vi), và **Cognitive Decompression** (giải tỏa tải nhận thức).
- Ranh giới an toàn (CP-12): đây là workflow tự phản tư và tự quản trị cá nhân, **không phải** công cụ chẩn đoán hay trị liệu lâm sàng; khi có dấu hiệu vượt phạm vi hỗ trợ an toàn, AI phải dừng suy diễn sâu và đề nghị chủ sở hữu tìm hỗ trợ chuyên môn phù hợp.

## Methodology baseline (Draft)
- Khung chính: **Gibbs' Reflective Cycle** (`Description → Feelings → Evaluation → Analysis → Conclusion → Action Plan`), áp dụng linh hoạt theo timebox.
- Vai trò AI: Socratic > Analytical > Collaborative; hỏi **một câu tập trung tại một thời điểm** để giữ tải nhận thức thấp (CP-07).
- Kỷ luật nhận thức (CP-04, Memory Model): phân biệt rõ `user_reported` (điều chủ sở hữu tự thuật) với `ai_inference` / `provisional_hypothesis` (gợi ý hoặc giả thuyết tạm thời của AI).

## Timebox — Approved constraint
- **Human Owner đặt thời lượng** cho mỗi phiên; không có thời lượng mặc định.
- AI điều chỉnh độ sâu (`quick check-in` hoặc full cycle) theo timebox đã đặt, hỏi trước khi gia hạn, và ghi nhận các phần chưa hoàn thành vào `unfinished_items`.

## Triggers & Preconditions
- **Triggers**: `User-driven` (chủ sở hữu khởi tạo), `Event-driven` (sau sự kiện đáng chú ý), hoặc `AI-suggested` (cần chủ sở hữu đồng ý trước khi bắt đầu).
- **Preconditions**:
  1. Có chủ đề hoặc check-in mở (`topic`).
  2. Có `timebox_minutes > 0` do chủ sở hữu xác định.
  3. Actor có quyền `workflow:run` và `memory:write` với mức độ nhạy cảm phù hợp (mặc định `sensitivity_level = 'sensitive'`).

## Candidate run & mandatory steps
1. `frame_and_timebox` *(Mandatory)*: xác nhận chủ đề, mục tiêu phiên và `timebox_minutes`.
2. `load_minimal_context`: truy xuất có chọn lọc ngữ cảnh gần nhất (`personal_context` và `review_results` giới hạn nhỏ); đánh dấu rõ dữ liệu thiếu (`missing_data_markers`).
3. `describe_and_feel`: ghi nhận trải nghiệm, sự kiện và trạng thái cảm xúc/năng lượng (`user_reported`; tùy chọn ghi `state_snapshots`).
4. `evaluate_and_analyze`: đánh giá điều hiệu quả/chưa hiệu quả và phân tích mẫu lặp, tách bạch `user_reported` với `ai_inference` / `provisional_hypothesis`.
5. `conclude_and_action`: rút ra bài học chính và tối đa một thử nghiệm nhỏ cho bước tiếp theo (không tự sửa vĩnh viễn workflow hay governance).
6. `consolidate_memory` *(Mandatory if write authorized)*: lưu có kiểm soát vào `observations`, `state_snapshots`, `review_results` (`review_type='personal_reflection'`); chỉ cập nhật `personal_context` (longitudinal profile) khi chủ sở hữu phê duyệt tường minh.
7. `collect_feedback` *(Mandatory)*: ghi nhận phản hồi sau phiên vào `feedback` để phục vụ vòng lặp *experiment-first*.

## Conversational UX rules (Draft — from run-1 feedback)
Rút ra từ phản hồi phiên thử nghiệm đầu tiên (`3/5` — *hơi máy móc hoặc chưa đủ sâu*):
1. **Ẩn chi tiết kỹ thuật trong lời thoại:** không hiển thị tên bước nội bộ, `checkpoint_version`, UUID hay nhãn schema giữa mạch phản tư; các metadata này chỉ được ghi ngầm qua MCP/CLI vào database.
2. **Đào sâu linh hoạt theo tín hiệu thật:** khi chủ sở hữu nhắc tới một điểm nghẽn hoặc tín hiệu rõ (ví dụ một đoạn trì trệ cụ thể), ưu tiên hỏi thẳng vào tình huống đó thay vì đi máy móc qua các câu hỏi mẫu cố định.
3. **Tự nhiên trong hội thoại, chặt chẽ trong lưu trữ:** vẫn giữ nguyên phân tách `user_reported` / `ai_inference` và quyền `sensitivity` ở tầng DB, nhưng diễn đạt ngắn gọn, tự nhiên như người đối thoại.

## Checkpoints, privacy & boundaries
- Trạng thái phiên và checkpoint được lưu qua `workflow_runs` để hỗ trợ tạm dừng và tiếp quản giữa các AI client (Level 6 portability target) mà không lặp lại bước đã hoàn thành.
- Mặc định `sensitivity_level = 'sensitive'`; mọi actor không đủ clearance sẽ bị từ chối và ghi vào `audit_logs`.
- **Graceful degradation**: nếu database không khả dụng, thông báo rõ giới hạn và không giả lập ghi thành công.
- **Public repo privacy**: tuyệt đối không commit nội dung phản tư cá nhân thật lên repository public; chỉ dùng synthetic fixtures để kiểm thử.

## TBD
- Phê duyệt chính thức workflow definition, chính sách lưu giữ/xóa phản tư nhạy cảm, tích hợp tổng hợp vào Weekly Review, và workspace hooks.
