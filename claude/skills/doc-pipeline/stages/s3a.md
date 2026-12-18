# Chặng 3a — Đồ họa Motion V3 (`Opus 5.5` đạo diễn + `Sonnet 5.5` subagents)

**Đọc:** `05_Renders/HANDOVER.md`, `04_Scripts_Code/FACT_CHECK.md`, `docs/DO_HOA_V3.md`, skill `documentary-graphics` (`SKILL_REGISTRY.json` + đúng 1–3 `skills/<id>/SKILL.md` đã chọn). Dùng **`doc.py <prj> lines [--words]`**, **`doc.py <prj> pool`**, **`doc.py <prj> gfxbrief`** (**KHÔNG** mở `narration.json`, `timeline.json`, `picks.json`, `JOB_*.json`).

**Ngưỡng cứng chống cháy hạn mức 5h:** Phim 20–25 phút chỉ tạo **12–22 đồ họa** (tối đa **6–10 custom hero L3/L4**; còn lại dùng family L1/L2 hoặc để footage sạch). Không bao giờ đẻ 40–50 MOV trừ khi người dùng yêu cầu rõ.

## Chế độ 1 — Mặc định tự hành (Claude làm trọn gói)
1. Tải đủ 4 font vai trò & khoá Art Direction:
   ```
   python doc.py <prj> fonts sync
   python doc.py <prj> style lock gfx
   ```
2. Đạo diễn `04_Scripts_Code/overlay_spec.py` + storyboard `04_Scripts_Code/heroes/Gnn.md` (chỉ L3/L4) → chạy `python doc.py <prj> overlays` → `python doc.py <prj> lint` (kiểm cảnh báo vượt ngưỡng đồ họa) → `python doc.py <prj> gfxbrief`.
3. Chia lô code song song: `python doc.py <prj> gfxpack --workers 4` → mở 3–4 subagent **Sonnet 5.5** (`Agent`, prompt **chỉ đọc đúng file `shard_NN_*.md`**, không nạp lại skill, 0 Chrome) viết `src/custom/<GID>_<kind>.jsx` song song.
4. Kiểm & duyệt trên B-roll thật:
   ```
   python doc.py <prj> checkgfx <all_ids>
   python doc.py <prj> reviewpack
   ```
   - **CHỈ mở xem các bảng gộp `reviewpack/board_*.jpg`** (cấm mở ảnh lẻ `Gnn_on_footage.jpg`/`Gnn_sheet.jpg` trừ 1 graphic đang sửa). Sửa mọi mẫu phẳng/lỗi dấu/che chủ thể rồi chạy lại `checkgfx` + `reviewpack`.
5. Ghi gộp QA & render toàn bộ `.mov`:
   ```
   python doc.py <prj> job <ids> --design-qa PASS --checks all=pass --note "..."
   python doc.py <prj> runjob <all_ids>
   ```
   *(2 worker song song, tái dùng ảnh QA của `checkgfx`, 0 Chrome thừa).*

## Chế độ 2 — Tùy chọn Bridge Antigravity (`agy_3a`, BẮT BUỘC tách 2 phiên)
**Cấm ngồi chờ Antigravity trong cùng 1 phiên Opus** (chờ >5 phút hết hạn Prompt Cache → nạp lại 200k+ token Opus với giá ×12.5!):
- **Phiên `3a-1` (`Opus 5.5`, `< 45k` ctx):** Làm bước 1–2 ở trên → ghi **1 `[LỆNH]` duy nhất** vào `AGENT_BRIDGE.md` giao Antigravity làm trọn bộ lô (code + `checkgfx` + `reviewpack`) → chạy `wake_antigravity.ps1 -Once -Force` → ghi `HANDOVER.md` rồi **ĐÓNG HẲN phiên 3a-1**.
- **Phiên `3a-2` (MỞ PHIÊN MỚI TINH bằng `Sonnet 5.5` hoặc `Opus 5.5`, `< 30k` ctx):** Đọc `HANDOVER.md` + `_bridge/scripts/read_bridge.ps1 -Last 2` + mở đúng `reviewpack/board_*.jpg` (cấm ảnh lẻ) → chạy 1 lệnh `job ... --design-qa PASS --checks all=pass` → ghi `[REVIEW]` để Antigravity chạy `runjob` xuất `.mov`.

**Xong khi:** `gfx_render DONE` và `gfx_quality DONE`. Ghi `HANDOVER.md` rồi dừng.
