---
name: doc-pipeline
description: Làm phim tài liệu lời dẫn AI bằng engine doc.py (v4.5): kịch bản, giọng AI33, quét B-roll NAS trước + stock, đồ họa Remotion V3, nhạc Suno/BGM, xuất timeline DaVinci Resolve mặc định (timeline.fcpxml) hoặc Premiere tùy chọn. Use for any documentary film task in "D:\4. bot\documentary", doc.py, timeline.fcpxml, timeline.xml, Resolve/Premiere, EDL markers, or "phim N".
---

# Doc Pipeline v4.5 (Progressive Disclosure — chỉ đọc thẻ của chặng đang làm)

`ENGINE` = `D:\4. bot\documentary\06. Kịch bản & Công cụ Code - Scripts & Engine\03. Doc Pipeline - Quy trình Phim tài liệu\` (cài máy mới: `SETUP_CLAUDE.md` + `python setup_check.py`).

## 1. Bộ định tuyến chặng (Mỗi chặng = 1 session mới, CHỈ đọc đúng 1 file dưới đây)

| Việc / Chặng | Model mặc định | File hướng dẫn duy nhất cần đọc |
|---|---|---|
| **Chặng 0 — Nhận kịch bản mới** (bắt buộc trước khi tạo dự án) | `Sonnet 5.5` | `docs/NHAN_KICH_BAN.md` (hỏi đúng 2 lượt `AskUserQuestion`, gồm cả `nas_folders` & tùy chọn `agy_3a`) |
| **Chặng 1 — Kịch bản + Giọng** | `Sonnet 5.5` | `stages/s1.md` (trong thư mục skill này) |
| **Chặng 2 — Tìm B-Roll (NAS trước) + Commons** | `Sonnet 5.5` | `stages/s2.md` |
| **Chặng 3a — Đồ họa Motion V3** *(tự hành hoặc Bridge 3a-1/3a-2)* | `Opus 5.5` *(subagent & `3a-2`: `Sonnet 5.5`)* | `stages/s3a.md` |
| **Chặng 3b — Dựng + Nhạc + Timeline DaVinci** | `Sonnet 5.5` | `stages/s3b.md` |
| **Chặng 4 — Góp ý EDL / QC bản cuối** | `Sonnet 5.5` | `stages/s4.md` |
| **Chạy tự động (`chain` / `overnight.py`)** | Điều phối: `Sonnet 5.5` | `docs/CHAY_TU_DONG.md` |
| **Tra cứu khác** (chỉ mở khi gặp) | — | Style: `docs/STYLES.md` · Lỗi NLE: `docs/TIMELINE_VA_BAI_HOC.md` · QC: `docs/QC_CHECKLIST.md` · Đồ họa chi tiết: `docs/DO_HOA_V3.md` + skill `documentary-graphics` + `doc-gfx-styles` |

> **Tiết kiệm token tối đa:** Đầu mỗi chặng chỉ đọc `05_Renders/HANDOVER.md` + đúng thẻ `stages/sX.md` ở trên. Dùng `doc.py <prj> status`, `lines`, `pool`, `gfxbrief` thay cho mở `narration.json`/`timeline.json`/`picks.json`/`JOB_*.json`. Xem đủ lệnh engine bất cứ lúc nào bằng `python doc.py`.

## 2. Luật cứng (bắt buộc mọi chặng)

1. **Đầu ra & NLE:** 1080p (4K chỉ khi được yêu cầu); **mặc định DaVinci Resolve** (`doc.py <prj> review` → `05_Renders/review/timeline[_vN].fcpxml`; Premiere là tùy chọn khi `editor=premiere`). **Không render phim cuối bằng ffmpeg.**
2. **Không sửa trực tiếp trong Resolve / Premiere:** không dùng MCP `davinci-resolve`, computer use hay `push` trừ khi được yêu cầu. Mọi chỉnh sửa đi qua engine tạo `timeline_vN` mới (không xóa/ghi đè bản cũ). Không cập nhật Resolve lên 21.1+.
3. **Đồ họa & Footage:** Footage kể chuyện trước; mục tiêu **12–22 đồ họa / phim 20–25 phút** (tối đa **6–10 custom hero L3/L4**), tuyệt đối không đẻ 40–50 MOV. Clip `generic` không bao giờ gắn tên địa danh thật.
4. **Dùng Antigravity (`agy_3a`):** **Cấm ngồi chờ Antigravity trong cùng 1 phiên Opus** (>5 phút hết hạn Prompt Cache) — bắt buộc tách 2 phiên `3a-1` (giao 1 `[LỆNH]` rồi đóng) và `3a-2` (phiên mới chỉ duyệt `reviewpack/board_*.jpg`).
5. **Cấm tuyệt đối:** không dùng OpenAI tạo ảnh; không dùng vidIQ tạo nhạc; không in/ghi/commit key trong `~/.docpipe/keys.env`; không xóa file (ưu tiên di chuyển hoặc ghi `## Chờ người dùng`); không sửa kho footage/NAS gốc; không đưa email/thông tin cá nhân ra dịch vụ ngoài.
6. **Phong cách & Font:** Chạy `doc.py <prj> style` đầu mỗi chặng; giữ Film Direction (`style.json`) và Art Direction (`gfx_skills.json`), đổi sau khi khóa phải `--note`. Phim tiếng Việt bắt buộc font có glyph Việt; tải gộp 4 vai trò bằng `doc.py <prj> fonts sync`.
7. **Không hỏi giữa chặng:** Session chặng **không dùng `AskUserQuestion`** và không mở thẻ `start_session` dạng `offer`. Gặp việc cần người dùng (thiếu key, thiếu NAS ban ngày, `BUDGET:`, muốn xóa file…) → chọn phương án an toàn không tốn tiền, ghi vào `## Chờ người dùng` trong `HANDOVER.md` rồi làm tiếp hoặc dừng gọn.
8. **Bàn giao cuối chặng:** Ghi `05_Renders/HANDOVER.md` (≤ 20 dòng: đã xong, quyết định, đầu vào chặng sau, **`## Chờ người dùng`**) → trả lời cuối ≤ 10 dòng rồi dừng. (Session người dùng tự mở để lại thẻ `own_initiative`; session do điều phối mở không đề xuất gì.)
