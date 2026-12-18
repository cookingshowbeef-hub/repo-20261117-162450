# Chạy tự động: session điều phối và chạy đêm

Đọc file này khi phiếu phim chọn `chain` hoặc `overnight`, hoặc khi người dùng muốn chạy liền nhiều chặng.

## Session điều phối (tự chuyển chặng, `chain`)

Khi người dùng muốn chạy liền các chặng ("làm phim N, tự chuyển chặng", "chạy hết các chặng"), session đang nói chuyện với người dùng là **session điều phối**. Nó không tự làm chặng nào. **Session điều phối nên chạy bằng `Sonnet 5.5` (`claude-sonnet-5-5`), không dùng Opus** (chờ các chặng con >5 phút trên Opus sẽ hết hạn cache và đốt oan 30–40% hạn mức 5 giờ).

**App chỉ cho tự mở session chặng khi chính người dùng đã nói muốn chạy các chặng thành session riêng.** Thiếu lời đó, mỗi lần mở chặng chỉ hiện thẻ "New task" chờ người dùng bấm (máy khác gặp 15/12/2026). Vì vậy:
- Người dùng mở chuỗi bằng một câu của chính họ, gửi cho session điều phối, ví dụ: **"Làm phim N, tự chuyển chặng, mỗi chặng một session riêng, đừng hỏi lại."** Câu này phải có trước khi mở chặng đầu tiên và phủ mọi chặng định chạy.
- Chỉ chọn `chain` ở phiếu phim là chưa chắc đủ. Nếu tin nhắn của người dùng chưa có lời như trên, trước khi mở chặng đầu tiên session điều phối nhắc họ gửi câu đó, đúng một lần, rồi chờ.
- Vẫn hiện thẻ "New task": coi như chuỗi chưa được mở. Nhắc người dùng gửi câu trên, không lặp lại thẻ.

1. Làm phiếu phim (`docs/NHAN_KICH_BAN.md`) nếu chưa có, rồi chạy `new --intake`.
2. Mở chặng kế tiếp bằng `start_session` với:
   - `initiation: "user_asked"`, `context: "fresh"`;
   - **`use_worktree: false`**: engine tìm thư mục dự án theo đường dẫn tương đối, nên worktree sẽ làm hỏng đường dẫn;
   - `model: "claude-sonnet-5-5"` cho chặng **1, 2 và 3b** (và cả phiên duyệt **3a-2** nếu dùng Bridge Antigravity); chỉ chặng **3a** (hoặc **3a-1** đạo diễn đồ họa) dùng `claude-opus-5-5`;
   - một brief ngắn gồm: đường dẫn dự án, số chặng, và câu "dùng skill doc-pipeline, chỉ đọc `05_Renders/HANDOVER.md` và cột Đọc của chặng này, không hỏi người dùng, hết chặng ghi bàn giao rồi dừng; session này do session điều phối mở nên không đề xuất thẻ New task cho chặng sau".
3. Khi app báo session chặng đã xong (`<side-sessions-event>`), session điều phối chỉ đọc `HANDOVER.md` (khoảng 20 dòng) và kiểm tra các file ở cột "Xong khi có" đã tồn tại. Đủ thì mở chặng sau theo bước 2.
4. Dừng chuỗi và báo người dùng khi:
   - chặng thiếu file đầu ra;
   - mục `## Chờ người dùng` có việc chặn chặng sau;
   - đã xong chặng 3b (ra `05_Renders/review/timeline.fcpxml` cho DaVinci Resolve; hoặc `premiere/timeline.xml` nếu `editor=premiere`). Chặng 4 (Góp ý) luôn chờ người dùng xem phim.

Ghi chú:
- Session điều phối không đọc kịch bản, spec hay ảnh, nên tốn rất ít token.
- Nếu app giữ báo cáo lại (chuỗi tự động quá dài mà người dùng không nhắn gì), người dùng nhắn một câu bất kỳ ("tiếp") là chuỗi chạy tiếp.
- Thứ tự chuẩn v4.5: `1 → 2 → 3a → 3b` chạy thông suốt không cần Antigravity hay dừng giữa chặng 3a. *(Nếu người dùng chọn chế độ Bridge Antigravity cho Chặng 3a: session điều phối mở **3a-1** bằng Opus viết `overlay_spec.py` + ghi 1 `[LỆNH]` xong **đóng hẳn 3a-1**; khi Antigravity hoàn thành, mở **3a-2 mới tinh** bằng Sonnet/Opus chỉ đọc `reviewpack/board_*.jpg` để chấm `PASS`, tuyệt đối không treo 1 phiên Opus chờ Antigravity quá 5 phút.)*

## Chạy đêm nhiều kịch bản (`tools/overnight.py`, người dùng chọn 02/12/2026)

Muốn đưa kịch bản vào chạy qua đêm thì dùng script này, không dùng session điều phối. Lý do: app giới hạn chuỗi báo cáo tự động, và không có gì mở lại session khi hạn mức hồi.

**Hàng đợi:** người dùng điền `D:\4. bot\documentary\08. Chạy đêm - Overnight\queue.json`. Lần chạy đầu không có file thì script tạo mẫu. Mỗi phim là một trong ba dạng:
- `{"intake": "<phiếu phim đã trả lời>"}`: cách chuẩn, phiếu lấy từ `docs/NHAN_KICH_BAN.md`.
- `script`, kèm tùy chọn `voice` / `speed` / `language` / `style` / `title`. Khóa bỏ trống thì engine đoán như phiếu phim; giọng là giọng của phim gần nhất cùng ngôn ngữ.
- `project` + `stages`: phim đã có.

Với phim mới, script tự tạo dự án bằng `new --intake` và giữ phiếu trong `phieu/`.

**Phim mới chạy đêm trọn 4 chặng `["1", "2", "3a", "3b"]`** (v4.5 — từ 16/12/2026). Vì Chặng 3a nay do Claude Opus tự tạo bằng subagent song song, tự duyệt trên `reviewpack` và xuất đủ `.mov` không cần Antigravity hay dừng chờ người dùng, `defaults.stages` trong hàng đợi mặc định là `["1", "2", "3a", "3b"]` — sáng dậy có sẵn `05_Renders/review/timeline.fcpxml` để mở trong DaVinci Resolve (hoặc `premiere/timeline.xml` nếu đặt `"editor": "premiere"`).

**Model:** `model` theo chặng, mặc định `{"1": "claude-sonnet-5-5", "2": "claude-sonnet-5-5", "3a": "claude-opus-5-5", "3b": "claude-sonnet-5-5"}` (ghi id đầy đủ: alias `opus`/`sonnet` của CLI vẫn trỏ về bản 5.0). Sonnet tốn ít hơn Opus khoảng 2,5–5 lần; chặng 1, 2, 3b đều chạy Sonnet, chỉ riêng phiên chính chặng 3a dùng Opus để đạo diễn & thẩm định thị giác đồ họa (subagent viết code JSX bên trong 3a cũng chạy Sonnet).

**Chạy:**
1. `python tools/overnight.py --dry-run` để kiểm tra hàng đợi.
2. `python tools/overnight.py` trước khi ngủ.
3. Sáng ra đọc `overnight_report.md` cạnh hàng đợi.

**Cách script chạy:**
- Mỗi chặng là một `claude -p` riêng, dùng đúng skill doc-pipeline và đúng bảng chặng.
- Chặng kết thúc bằng dòng `STAGE_DONE` hoặc `STAGE_BLOCKED: <lý do>`. Gặp lượt chạy có brief như vậy thì làm đúng một chặng, không hỏi gì, và dòng cuối phải là một trong hai dòng đó.
- Hết hạn mức thì script chờ đến khi hồi rồi chạy tiếp cùng session.
- Chạy lại script sẽ bỏ qua các chặng đã xong.
- Cần đăng nhập Claude CLI một lần (`claude auth login`). Script tự kiểm tra trước khi chạy.
