# Tổng quan hệ thống làm phim tài liệu (as-built, 07/12/2026)

Claude Code điều phối theo chặng → engine `doc.py` (Python) tính thời gian, tải tư liệu, render đồ họa Remotion → `05_Renders/premiere/timeline_vN.xml` cho Adobe Premiere. Người dùng chỉnh và xuất bản cuối.

| File | Nội dung |
|---|---|
| [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) | thành phần, data flow, nguồn sự thật, đồng bộ chữ, kiến trúc đồ họa V3 (ai quyết style / kỹ thuật / composition / render, thứ tự ưu tiên), session & context |
| [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) | cây thư mục ROOT, engine, `~/.docpipe`, skill, memory; cấu trúc một phim (Jakarta) và phần graphics mới (Yellowstone), đánh dấu REQ/OPT/AUTO |
| [PRODUCTION_WORKFLOW.md](PRODUCTION_WORKFLOW.md) | chặng 0–4: mục đích, vào/ra, lệnh, model, điều kiện xong, QA, lỗi, resume |
| [SKILL_TOOL_INVENTORY.md](SKILL_TOOL_INVENTORY.md) | skill (deployed / experimental / guidance-only) với kích thước đo được; tool, gói, MCP, dịch vụ AI kèm phiên bản và trạng thái |
| [SYSTEM_STATUS.md](SYSTEM_STATUS.md) | token đã đo, git và phục hồi, sức khỏe kiến trúc (trùng lặp, đường dẫn cứng, rủi ro phim dài) |

**Nhanh**
- Bản ổn định: `1bce2cb`; V3 đồ họa + Muse fallback **chưa commit** (20 M, 44 ??).
- Đồ họa V3: đã build, chưa có template nào được duyệt cho phim thật; B01 (Lean Worker) chờ duyệt.
- Rủi ro lớn nhất: node_modules Remotion của mọi phim trỏ vào thư mục phim 01 Amazon; connector MCP toàn tài khoản đội context ~95k/lượt; `claude -p` không MCP đang BLOCKED (cần `/login`).
- Tài liệu gốc đã dùng lại: `docs/archive/GFX_V3_REPORT.md`, `archive/GFX_V3_AUDIT.md`, `DO_HOA_V3.md`, `QUY_TRINH.md`, skill `doc-pipeline`, `documentary-graphics` registries, `TEST_REPORT.md` Yellowstone.
