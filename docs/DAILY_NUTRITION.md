# Daily Nutrition Check-in v0.1

Status: Draft — Experimental baseline.

## Metadata
- `id`: `daily_nutrition`
- `version`: `0.1`
- `status`: `Draft`
- `authority`: [Product Constitution v0.2](PRODUCT_CONSTITUTION.md), [Memory Model v0.1](MEMORY_MODEL.md), [AI Interaction Standard v0.1](AI_INTERACTION_STANDARD.md)

## Purpose & Boundaries
- Hỗ trợ tự nhận thức thói quen ăn uống hàng ngày thông qua ước lượng nhanh **calories (`kcal`)**, **macros (`protein_g`, `carbs_g`, `fat_g`, `fiber_g`)** và cân bằng dinh dưỡng tổng thể.
- **Ranh giới an toàn (CP-12):** đây là công cụ theo dõi cá nhân nhẹ, **không phải** tư vấn y khoa hay điều trị dinh dưỡng lâm sàng.
- **Tối giản nhận thức (CP-07):** không ép cân đo gram chi li; chấp nhận mô tả theo bát/đĩa/phần ăn.

## Trigger & Flow (1–2 turns)
- **Trigger:** `User-driven` theo yêu cầu (ví dụ: *"hỏi tôi hôm nay ăn gì"*).
- **Luồng thực hiện:**
  1. AI hỏi một câu gọn về các bữa ăn chính, đồ ăn vặt và đồ uống có năng lượng trong ngày.
  2. AI trả về bảng ước lượng calo & macro từng món/bữa, tổng cộng trong ngày, ghi chú rõ sai số ước lượng (`~±15–20%` khi không cân đo) và 2–3 nhận xét cân bằng (đạm, rau/chất xơ, tinh bột, đường/dầu mỡ).
  3. Lưu cục bộ vào PostgreSQL qua `memory_log_nutrition` (MCP) hoặc `log-nutrition` (CLI), mặc định mức `sensitive`.

## Epistemic Governance & Privacy
- **Tách bạch dữ liệu (Memory Model):**
  - Bữa ăn gốc do chủ sở hữu kể → `observations` (`domain='nutrition'`, `epistemic_type='user_reported'`, `verification_status='verified'`).
  - Ước lượng calo/macro & nhận xét của AI → `state_snapshots` (`snapshot_type='daily_nutrition_estimate'`, `epistemic_type='ai_inference'`, `verification_status='unverified'`, `evidence_refs` trỏ về `observations.id`).
- **Quyền riêng tư:** dữ liệu ăn uống chỉ lưu ở database riêng tư cục bộ; tuyệt đối không commit nhật ký ăn uống thật lên repository public.

## TBD
- Cá nhân hóa ngưỡng tham chiếu calo/protein theo cân nặng và mục tiêu trong `personal_context` (chỉ bật khi chủ sở hữu chọn), đối chiếu năng lượng/tinh thần với `observations`.
