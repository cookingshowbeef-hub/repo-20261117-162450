# Ổn định V3 — Phase 5: Lean Execution (08/12/2026)

Không commit, không push, không gọi AI33. Không render lại Yellowstone hay Jakarta. Benchmark chỉ render B01 trên hai bản sao trong scratchpad, mỗi bản một lần. Junction phim cũ không đổi. B01 determinism vẫn là NEEDS_REVIEW. Chưa làm Phase 6.

## 0. Trạng thái và cấu hình còn treo
- **Checkpoint** `_checkpoints/v3_candidate_20261208_p4/`: 117 file (29 sửa, 88 mới) và `RESTORE.md`. Đã thử khôi phục: **117/117 sha256 khớp**. Các checkpoint trước giữ nguyên.
- **Yellowstone `src/style.json`:**
  - Xem diff trước khi ghi. Chỉ có 2 dòng đổi: `accent #6FAEDB → #b4522a` và thêm `water #2f7d93`. Không phải chép font, không có cảnh báo.
  - Đã ghi bằng `write_gfx`. `status` của style giờ là DONE.
  - Bản cũ lưu ở scratchpad `ys_style_before.json`.
  - Không component nào của Yellowstone đọc style.json (màu ghi cứng), nên **không render lại**.
- Phim 16, phim 19 và Jakarta G90 không đụng tới.

## 1. Claude CLI
- **Bản và đăng nhập:** Claude Code **2.1.238**. `claude auth status` báo `loggedIn: true, authMethod: claude.ai, subscriptionType: pro`. Vẫn dùng gói Pro qua OAuth, không chuyển sang API billing.
- **Tham số dùng:** `-p`, `--strict-mcp-config`, `--mcp-config`, `--tools`, `--disable-slash-commands`, `--allowedTools`, `--permission-mode acceptEdits`, `--add-dir`, `--model`, `--output-format stream-json|json`, `--max-budget-usd`, `--resume`.
- **Không dùng `--bare`:** chế độ này chỉ nhận `ANTHROPIC_API_KEY`, tức là tính tiền theo API.
- **Không dùng `--setting-sources ""`:** tổng token không giảm, mà lại bỏ luật permission của user.
- **MCP rỗng cho worker:** `~/.docpipe/worker/mcp_empty.json` (`{"mcpServers":{}}`), chỉ nằm trên máy. Không tắt connector nào của tài khoản: cờ strict chỉ áp dụng cho lần chạy đó.

## 2. Cách khởi động
### Lean Worker
```
python tools/lean_worker.py <prj> <id> --task-file yeu_cau.md [--model claude-sonnet-5-5] [--budget 3] [--rounds 2] [--resume SESSION] [--dry]
```
1. Chạy `doc.py <prj> job <id>` (engine, không dùng AI). Nếu manifest thiếu dữ liệu thì dừng.
2. Viết `06_Graphics/jobs/<id>.brief.md` (khoảng 4,5 KB). Brief gồm:
   - yêu cầu;
   - danh sách file cần đọc: manifest, SKILL.md của Graphics Skill được chọn, component, style frame nếu có, các module được import;
   - các Motion Technique **liên quan**, trích từ `docs/TECHNIQUE_REGISTRY.json` và chép thẳng vào brief;
   - lệnh `runjob` / `job`;
   - luật: tối đa N vòng render, không đọc docs/memory/engine, giữ cue khóa, Visual vẫn PENDING;
   - mẫu JSON trả về (dưới 120 chữ).
3. Gọi `claude -p` với cấu hình **lean**:
   - `--strict-mcp-config` + MCP rỗng;
   - `--tools Read,Glob,Grep,Bash,Edit,Write`;
   - `--disable-slash-commands`, tức không nạp danh sách skill (worker tự đọc file skill qua brief);
   - `--permission-mode acceptEdits`, cwd = thư mục dự án, `--add-dir` = thư mục skill;
   - Bash chỉ được chạy `doc.py <prj> runjob|job <id>`;
   - biến môi trường `BASH_*_TIMEOUT` để render chạy chặn tới xong, không phải polling.
4. Toàn bộ transcript ghi vào `06_Graphics/jobs/logs/<id>_worker_<profile>_<time>.jsonl`, kèm một file `.json` tóm tắt: model, tool, MCP, context nền, token, số API call, thời gian, số lần render, số lần sửa, các lần bị từ chối quyền, session_id và trạng thái engine. Màn hình chỉ in **một dòng JSON ngắn**.

`--profile full` dùng cấu hình bình thường của tài khoản, cùng brief và cùng quyền. Chỉ dùng để benchmark.

### Lean Director
Mở session mới. Không đọc lại engine, docs hay audit:
1. `python doc.py <prj> status --json`: lấy các phần chưa DONE.
2. `HANDOVER.md`: chỉ đọc phần đầu.
3. Đọc yêu cầu của người dùng, viết `<id>.creative.json` nếu cần, rồi chạy `doc.py <prj> job <id>`. Không mở manifest hay source.
4. Chạy `tools/lean_worker.py`. Director chỉ nhận dòng JSON ngắn, không đọc log của worker.
5. Quyết định: DONE, thêm một vòng worker, hoặc hỏi người dùng (Visual).

Trong benchmark, director là `claude -p` lean với 2 tool (Read, Bash), Bash chỉ được chạy `status` và `job`. Lượt 2 dùng `--resume` lại session của lượt 1.

## 3. Smoke test (chỉ đọc)
| Kiểm tra | Kết quả |
|---|---|
| MCP không liên quan | **0 server** được nạp, 6 tool, 0 skill trong danh sách. Cấu hình mặc định trong thư mục engine nạp **6 server, 278 tool, 27 skill** |
| Worker đọc đúng file | Đọc được manifest (6 cue; "can be decisive" = 11.89 s, tức đầu cụm từ, đúng theo Phase 4), SKILL.md của gfx-scientific-mechanism và component |
| Ngoài phạm vi | Bản đầu cho phép `Read` chung nên **đọc được** docs của engine. Đã sửa: bỏ quyền chung, chỉ còn đọc trong thư mục làm việc. Thử lại: đọc `docs/QUY_TRINH.md` → **DENIED**. Phép thử với `keys.env` bị lớp phân loại an toàn chặn ngay từ phía điều phối; không file bí mật nào bị đọc |
| Graphics Skill | Đọc trực tiếp SKILL.md qua brief, không cần Skill tool |
| Lệnh engine | `runjob B01 --dry-run`: DRY_RUN, cache hit (fingerprint f8484b7c711d1979), không bị từ chối quyền |
| Lưu trạng thái / resume | Engine: `state.json` (đã kiểm ở Phase 4). Session: `--resume <session_id>` trả lời đúng câu đã nói trước đó |
| Chi phí smoke | 34.931 token quy đổi, 7 call, 14 giây |

## 4. Context trước và sau (lượt đầu, câu hỏi "OK", Sonnet 5.5)
| Cấu hình | Tool | MCP | Context nền (token) |
|---|---|---|---|
| Mặc định, cwd engine | 278 | 6 | **62.023** |
| Mặc định, cwd scratch (cấu hình A của benchmark) | 29 | 0 (không nạp) | 44.165 |
| Lean + danh sách skill | 7 | 0 | 23.352 |
| **Lean (worker)** | 6 | 0 | **17.4k–18.8k** (giảm 70% so với 62k) |

## 5. Benchmark (một lần, B01 Yellowstone, bản sao)
- **Nhiệm vụ** (cho cả hai): thêm bảng chú thích màu vào B01.
  - Ba dòng: WATER TABLE, ROOTS, OLD STREAM LEVEL; mỗi dòng có mẫu nét đúng như trong graphic.
  - Typography của world-label, palette khóa, plate giấy, góc trên phải trong vùng title-safe.
  - Mỗi dòng hiện theo cue của manifest, ease 10–12 frame.
  - Bắt buộc TECHNICAL_PASS; tối đa 2 vòng render.
- **Điều kiện chung:** cùng model `claude-sonnet-5-5`, cùng brief, cùng quyền, cùng bản sao (B01 v1, cache hit).
- **A** = một session cấu hình đầy đủ (cách làm cũ: một session làm hết).
- **B** = Lean Director (2 lượt) + Lean Worker.

| | A (full, 1 session) | B director lượt 1 | B worker | B director lượt 2 | **B tổng** |
|---|---|---|---|---|---|
| Model | sonnet-5-5 | sonnet-5-5 | sonnet-5-5 | sonnet-5-5 | |
| Context nền | 44.165 | ~17.2k | 17.483 | (resume) | |
| Input mới | 24 | 6 | 22 | 2 | 30 |
| Cache write | 152.768 | 17.199 | 64.060 | 957 | 82.216 |
| Cache read | 883.438 | 32.082 | 416.589 | 17.199 | 465.870 |
| Output | 6.220 | 784 | 5.591 | 166 | 6.541 |
| API call | 23 | 5 | 22 | 1 | 28 |
| **Token quy đổi** | **310.428** | 28.633 | 149.711 | 3.748 | **182.092** |
| Giá quy đổi (USD, CLI báo) | 1,275 | 0,125 | 0,593 | 0,013 | 0,731 |
| Thời gian | 300 s | 12 s | 241 s | 6 s | 259 s |
| Render / vòng sửa | 1 / 1 | — | 1 / 1 | — | 1 / 1 |
| Technical QA | TECHNICAL_PASS v2 | — | TECHNICAL_PASS v2 | — | TECHNICAL_PASS v2 |

- **Công thức:** quy đổi = input + cache write ×1,25 + cache read ×0,1 + output ×5 (giống `SYSTEM_STATUS.md`).
- **So sánh:**
  - B tổng giảm **41,3%** so với A.
  - Riêng worker giảm 51,8%.
  - Overhead của director là 32.381 token (17,8% của B). Lượt 2 chỉ tốn 3.748, vì director chỉ đọc một dòng JSON.
- **Lưu ý về so sánh:**
  - A chạy trong thư mục scratch nên không nạp MCP: nền 44k thay vì 62k như trong thư mục phim thật. A vì vậy **thấp hơn** chi phí thật của cách làm cũ.
  - Ước tính, nếu cộng 17,9k nền cho mỗi call của A, mức giảm sẽ vào khoảng 50%. Đây chỉ là ước tính; con số đo được là **NOT_MEASURED**.
- **Kết luận về mục tiêu 40–50%:** lần đo này nằm trong khoảng, nhưng **chỉ có n = 1 mỗi bên**, chưa biết độ dao động. Vì vậy **chưa đánh dấu đạt**; cần thêm vài job thật để xác nhận.
- **Chất lượng:**
  - So khung QA 11.0 s của A và B: cả hai đúng yêu cầu, gần như giống hệt. Ba dòng có mẫu nét khớp graphic, dùng gkit label và INK, plate rgba(239,230,212,0.85), không chồng lấn. Giờ xuất hiện theo cue 4.05 / 6.47 / 10.63 s.
  - B tự kiểm các mốc 5.5 / 7.0 / 11.0 / 16.5 s.
  - Không bên nào chuyển sang lối minimalist hay template.
  - **Visual approval: PENDING**, chờ người dùng xem.

## 6. Blocker và lưu ý
- **Contact sheet của `gfx_qa.py sheet`** với B01 chỉ khoảng 20 KB; worker B báo trông như đen, độ sáng 0–230. Bản v1 trước đó cũng vậy. Bước này vẫn báo ok, nên đây là lỗi có từ trước của công cụ sheet với MOV alpha. Ảnh QA từng khung vẫn tốt. **NEEDS_REVIEW**, chưa sửa (ngoài phạm vi).
- Director lượt 2 thấy dòng `result` bị cắt ở 700 ký tự, nên trả về ASK_PERSON. Muốn director tự quyết thì nên tăng giới hạn hoặc đọc `open_issues` từ file `.json` tóm tắt.
- Một lần benchmark chưa đủ để kết luận mức tiết kiệm.
- Tiêu đề "THE BANK AND THE WATER TABLE" của B01 bị cây liễu che: lỗi có từ trước, không thuộc nhiệm vụ.
- B01 determinism: NEEDS_REVIEW. Phim 16, phim 19, Jakarta G90: giữ nguyên như báo cáo Phase 4.
- Scratchpad chứa: `ys_job` (MOV v1 1,9 GB) và `bench_A`/`bench_B`. MOV v1 trong hai bản sao là hardlink; mỗi bản sao có thêm một MOV v2 khoảng 1,9 GB. Xóa được khi người dùng đồng ý.
- V3/Muse chưa commit. 11 phim cũ vẫn dùng runtime Amazon.

## 7. File đã đổi
- **Mới (repo, chưa commit):** `tools/lean_worker.py`, `docs/system/STABILIZATION_PHASE5.md`.
- **Sửa (repo + bản cài `~/.claude/skills`, giữ khớp):**
  - `claude/skills/documentary-graphics/SKILL.md`: thêm 1 câu về lean_worker;
  - `claude/skills/doc-pipeline/SKILL.md`: thêm 1 dòng lệnh.
- **Ngoài repo:**
  - `~/.docpipe/worker/mcp_empty.json`;
  - `_tests/01. Yellowstone…/06_Graphics/remotion/src/style.json` (đồng bộ);
  - checkpoint p4.
- **Scratchpad:** `p5/` (task, script benchmark, log), `bench_A`, `bench_B`.

## 8. Token của chính session điều phối này
Đây là session dài, không phải Lean Director. Lúc viết báo cáo: context 199k / 400k. Hạn mức Pro 5 giờ đã dùng 55% (đầu Phase 5 là 44%). Phần đó gồm cả các lần chạy `claude -p` của smoke và benchmark, vì chúng dùng chung hạn mức.
