# Muse-Chat-MCP (tùy chọn): tạo video bằng Meta Muse

[Muse-Chat-MCP](https://github.com/duclm1x1/Muse-Chat-MCP) là MCP server cộng đồng (không chính thức). Nó điều khiển một cửa sổ Chrome riêng đã đăng nhập muse.ai để Claude nhắn Muse tạo ảnh/video rồi tải về.

**Chỉ cài bản đã đọc mã và vá:** commit `6c00e8c` + `muse-local.patch` trong thư mục này. Bản vá làm hai việc:

1. `muse-server.mjs`: **tắt mặc định** cổng HTTP 8787 (OpenAI shim). Cổng đó không có mật khẩu và cho mọi trang web gọi vào (CORS `*`), nên trang lạ có thể điều khiển Muse bằng tài khoản của bạn, đính kèm file bất kỳ trên máy, hay ghi file vào thư mục bất kỳ.
2. `muse-driver.mjs`: bỏ hai cờ che dấu tự động hoá với Meta (`--disable-blink-features=AutomationControlled`, gỡ `--enable-automation`).

Nếu `git pull` lên bản mới thì đọc lại mã và vá lại. Đừng khôi phục hai cờ ở mục 2.

## Cài

Cần Node.js (bước 3 của `SETUP_CLAUDE.md`).

```
git clone https://github.com/duclm1x1/Muse-Chat-MCP.git "%USERPROFILE%\.docpipe\muse-chat-mcp"
cd "%USERPROFILE%\.docpipe\muse-chat-mcp"
git checkout 6c00e8cf1bf2fb6718740e0c20d3578fb4c47286
git apply "<ENGINE>\tools\muse-mcp\muse-local.patch"
npm install --ignore-scripts
```

Đăng ký với Claude Code. Chạy lệnh này trong thư mục làm việc của người dùng (ví dụ `D:\4. bot\documentary`):

```
claude mcp add muse --scope local -e MUSE_SHIM_PORT=0 -e "MUSE_PROFILE_DIR=%USERPROFILE%\.docpipe\muse-chat-mcp\.muse-profile" -- "C:\Program Files\nodejs\node.exe" "%USERPROFILE%\.docpipe\muse-chat-mcp\muse-server.mjs"
```

Mở session mới để các tool `muse_*` hiện ra. Lần đầu gọi `muse_login`: cửa sổ Chrome mở muse.ai, **người dùng tự đăng nhập Meta**. Cookie nằm trong `.muse-profile`, không bao giờ chép vào repo này.

## Dùng

- `muse_chat { prompt }` → chờ khoảng 2 phút → `muse_read_chat` để thấy tin nhắn có video → `muse_media { download: true, dir }`.
- `muse_media` tải **mọi** media trong chat, không chỉ cái mới nhất. Lấy đúng blob id ở tin nhắn cuối rồi xoá phần còn lại.
- `new_thread: true` không mở được chat mới (lệnh vẫn rơi vào Main chat).

## Giới hạn

- Clip cố định **10 giây**, 24 fps, H.264 + AAC.
- Độ phân giải **dưới 1080p**: 16:9 ra 1280×720, 9:16 khoảng 704×1248. Không chọn được độ phân giải.
- Link tải hết hạn sau khoảng 2 ngày.
- Công cụ không chính thức, có thể trái điều khoản của Meta. Muse đổi giao diện là hỏng.

Phim mình render 1080p, nên clip Muse chỉ hợp cho chỗ ngắn, có upscale. Trong quy trình, Muse là bước dự phòng của chặng 2 khi thiếu b-roll: luật dùng (cảnh chung, prompt, nâng 1080p, tối đa 6 clip, ghi `muse_log.md`) ở `docs/QUY_TRINH.md` mục 3, "Thiếu b-roll". Cần 1080p thì dùng vidIQ (Veo 3.1, Seedance 2, Wan 3).
