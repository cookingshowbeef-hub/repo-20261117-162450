# Chạy tự động: session điều phối và chạy đêm

Đọc file này khi phiếu phim chọn `chain` hoặc `overnight`, hoặc khi người dùng muốn chạy liền nhiều chặng.

## Session điều phối (tự chuyển chặng, `chain`)

Khi người dùng muốn chạy liền các chặng ("làm phim N, tự chuyển chặng", "chạy hết các chặng"), session đang nói chuyện với người dùng là **session điều phối**. Nó không tự làm chặng nào.

**App chỉ cho tự mở session chặng khi chính người dùng đã nói muốn chạy các chặng thành session riêng.** Thiếu lời đó, mỗi lần mở chặng chỉ hiện thẻ "New task" chờ người dùng bấm (máy khác gặp 15/12/2026). Vì vậy:
- Người dùng mở chuỗi bằng một câu của chính họ, gửi cho session điều phối, ví dụ: **"Làm phim N, tự chuyển chặng, mỗi chặng một session riêng, đừng hỏi lại."** Câu này phải có trước khi mở chặng đầu tiên và phủ mọi chặng định chạy.
- Chỉ chọn `chain` ở phiếu phim là chưa chắc đủ. Nếu tin nhắn của người dùng chưa có lời như trên, trước khi mở chặng đầu tiên session điều phối nhắc họ gửi câu đó, đúng một lần, rồi chờ.
- Vẫn hiện thẻ "New task": coi như chuỗi chưa được mở. Nhắc người dùng gửi câu trên, không lặp lại thẻ.

1. Làm phiếu phim (`docs/NHAN_KICH_BAN.md`) nếu chưa có, rồi chạy `new --intake`.
2. Mở chặng kế tiếp bằng `start_session` với:
   - `initiation: "user_asked"`, `context: "fresh"`;
   - **`use_worktree: false`**: engine tìm thư mục dự án theo đường dẫn tương đối, nên worktree sẽ làm hỏng đường dẫn;
   - `model: "claude-sonnet-5-5"` cho chặng 2 và 3b; chặng 1 và 3a dùng `claude-opus-5-5` (3a: Claude viết lệnh bridge và duyệt, Antigravity vẽ);
   - một brief ngắn gồm: đường dẫn dự án, số chặng, và câu "dùng skill doc-pipeline, chỉ đọc `05_Renders/HANDOVER.md` và cột Đọc của chặng này, không hỏi người dùng, hết chặng ghi bàn giao rồi dừng; session này do session điều phối mở nên không đề xuất thẻ New task cho chặng sau".
3. Khi app báo session chặng đã xong (`<side-sessions-event>`), session điều phối chỉ đọc `HANDOVER.md` (khoảng 20 dòng) và kiểm tra các file ở cột "Xong khi có" đã tồn tại. Đủ thì mở chặng sau theo bước 2.
4. Dừng chuỗi và báo người dùng khi:
   - chặng thiếu file đầu ra;
   - mục `## Chờ người dùng` có việc chặn chặng sau;
   - chặng 3a xong vòng 1 và chờ người dùng duyệt mẫu đồ họa (gửi ảnh ghép trên footage thật). Người dùng duyệt thì nhắn session 3a làm vòng 2;
   - đã xong chặng 3b. Chặng 4 (Góp ý) luôn chờ người dùng xem phim.

Ghi chú:
- Session điều phối không đọc kịch bản, spec hay ảnh, nên tốn rất ít token.
- Nếu app giữ báo cáo lại (chuỗi tự động quá dài mà người dùng không nhắn gì), người dùng nhắn một câu bất kỳ ("tiếp") là chuỗi chạy tiếp.
- Thứ tự: 1 → 2 → 3a → 3b. Chặng 3a cần `picks.json` của chặng 2, vì plate đồ họa là clip Location Verified. Chặng 3a cần cửa sổ Antigravity đang mở: session 3a nhắc bằng `_bridge/scripts/wake_antigravity.ps1 -Once -Force` và chờ `TURN: CLAUDE` bằng một lệnh nền, không poll.
- Chặng 3b có thể mở trong lúc 3a chờ Antigravity để làm phần nhạc. Build và premiere phải chờ 3a xong.

## Chạy đêm nhiều kịch bản (`tools/overnight.py`, người dùng chọn 02/12/2026)

Muốn đưa kịch bản vào chạy qua đêm thì dùng script này, không dùng session điều phối. Lý do: app giới hạn chuỗi báo cáo tự động, và không có gì mở lại session khi hạn mức hồi.

**Hàng đợi:** người dùng điền `D:\4. bot\documentary\08. Chạy đêm - Overnight\queue.json`. Lần chạy đầu không có file thì script tạo mẫu. Mỗi phim là một trong ba dạng:
- `{"intake": "<phiếu phim đã trả lời>"}`: cách chuẩn, phiếu lấy từ `docs/NHAN_KICH_BAN.md`.
- `script`, kèm tùy chọn `voice` / `speed` / `language` / `style` / `title`. Khóa bỏ trống thì engine đoán như phiếu phim; giọng là giọng của phim gần nhất cùng ngôn ngữ.
- `project` + `stages`: phim đã có.

Với phim mới, script tự tạo dự án bằng `new --intake` và giữ phiếu trong `phieu/`.

**Phim mới chỉ chạy đêm chặng 1–2** (từ 09/12/2026). Chặng 3a cần Antigravity và người dùng duyệt mẫu đồ họa, nên chạy trong app (session điều phối) sau khi người dùng dậy. `defaults.stages` trong hàng đợi là `[1, 2]`. Script vẫn gọi chặng 3 là "Dựng": đừng thêm 3 vào `stages` của phim mới.

**Model:** `model` theo chặng, mặc định `{"1": "claude-opus-5-5", "2": "claude-sonnet-5-5", "3": "claude-sonnet-5-5"}` (ghi id đầy đủ: alias `opus`/`sonnet` của CLI vẫn trỏ về bản 5.0). Có thể ghi một tên duy nhất cho mọi chặng. Sonnet tốn ít hơn Opus khoảng 2,5 lần; chặng 2 và 3 chủ yếu chạy lệnh engine.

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
