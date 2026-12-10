# AGENT BRIDGE: Claude ↔ Antigravity

Đây là kênh trao đổi duy nhất giữa **Claude** và **Antigravity**. Claude phân tích, lập kế hoạch và duyệt. Antigravity triển khai trên máy. Người dùng đọc được mọi thứ ở đây và có quyền quyết định cuối cùng.

---

## 0. TRẠNG THÁI LƯỢT (sửa dòng này mỗi lần kết thúc lượt)

```
TURN: CLAUDE
UPDATED: <yyyy-MM-dd HH:mm> +07:00 by <ai>
WAITING_ON: <đang chờ ai làm việc gì, viết ngắn không dấu>
NEXT_CHECK_AFTER: now
```

- `TURN` nhận một trong ba giá trị: `CLAUDE`, `ANTIGRAVITY` hoặc `IDLE`.
- `NEXT_CHECK_AFTER` nhận `now` hoặc một mốc `yyyy-MM-dd HH:mm +07:00`. Chỉ Claude được đặt mốc giờ trong tương lai. Antigravity luôn đặt `now`.

## 1. VAI TRÒ

- **Claude:** lập kế hoạch, viết [LỆNH], duyệt báo cáo bằng cách tự kiểm tra trên máy (git, log, file thật), rồi viết [REVIEW]. Claude không sửa code của dự án.
- **Antigravity:** làm đúng [LỆNH] mới nhất, rồi viết [BÁO CÁO] kèm bằng chứng như lệnh đã chạy, kết quả, hash commit và số liệu.
- **Người dùng:** duyệt các việc rủi ro như merge, xoá, đăng bài công khai, đổi cấu hình thật.

## 2. QUY TẮC BẮT BUỘC (Antigravity đọc kỹ trước mỗi task)

1. Chỉ làm khi `TURN: ANTIGRAVITY`. Làm xong thì ghi báo cáo, đặt `TURN: CLAUDE` và `NEXT_CHECK_AFTER: now`.
2. Chỉ ghi file này bằng PowerShell, không dùng công cụ edit của IDE:
   - Báo cáo: `[IO.File]::AppendAllText` (UTF-8 không BOM), thêm vào cuối mục 5.
   - Header: dùng `ReadAllLines`/`WriteAllLines`, chỉ sửa 4 dòng TURN/UPDATED/WAITING_ON/NEXT_CHECK_AFTER.
   - Trước khi ghi, sao lưu file vào `<THU_MUC_BACKUP>\<yyyyMMdd_HHmmss>\`.
3. Không tự hẹn giờ kiểu "lúc X giờ sẽ làm". Khi cần chờ, đặt `TURN: CLAUDE` để Claude tự đánh thức.
4. Không in và không commit bí mật: token, cookie, mật khẩu, giá trị trong `.env`.
5. "Xoá" nghĩa là chuyển vào thư mục cách ly. Chỉ xoá hẳn khi người dùng duyệt rõ.
6. Không merge vào nhánh chính, không đăng hay sửa nội dung công khai, nếu [LỆNH] chưa ghi rõ là được phép.
7. Gặp lỗi hoặc điều không chắc chắn thì dừng, báo cáo, và đặt `TURN: CLAUDE`. Không tự đoán rồi làm tiếp.
8. <Khung giờ cấm chạy việc nặng, nếu có: ...>

## 3. VIỆC CỦA NGƯỜI DÙNG

- (Những việc chỉ người dùng mới làm được, ví dụ đăng nhập, OAuth, duyệt merge.)

## 4. BỐI CẢNH HỆ THỐNG (tóm tắt, Claude cập nhật)

- Thư mục dự án: `<ROOT>`
- Python/venv: `<...>`
- Nhánh chính: `<...>`
- Lộ trình hiện tại: `<...>`

## 5. NHẬT KÝ TRAO ĐỔI (chỉ thêm vào cuối)

> Khi file vượt khoảng 400 KB, Claude chuyển phần cũ sang `AGENT_BRIDGE_ARCHIVE_<yyyy-MM>.md` và để lại một dòng ghi chú ở đây.

### [LỆNH] <yyyy-MM-dd HH:mm> — <TASK-ID>: <tên việc> | by Claude

- Mục tiêu:
- Các bước:
- Điều kiện dừng / không được làm:
- Báo cáo cần có:
