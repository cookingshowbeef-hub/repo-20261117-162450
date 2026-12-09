# Quy trình sản xuất thật (kịch bản → Premiere XML)

Tên chặng lấy từ `claude/skills/doc-pipeline/SKILL.md` (bảng "Một chặng = một session") và `docs/QUY_TRINH.md` (mục 0–9). Mỗi chặng = một session mới, kết thúc bằng `05_Renders/HANDOVER.md` (≤20 dòng, có `## Chờ người dùng`). Skill chung cho mọi chặng: `doc-pipeline`.

```mermaid
flowchart LR
  I[0. Nhận kịch bản<br/>intake] --> S1[1. Kịch bản + giọng<br/>Opus]
  S1 --> S2[2. Hình<br/>Sonnet]
  S1 --> S3a[3a. Đồ họa + nhạc<br/>song song được]
  S2 --> S3b[3b. Kế hoạch hình, build, premiere]
  S3a --> S3b
  S3b --> S4[4. Góp ý<br/>mỗi vòng 1 session]
  S4 -->|timeline_vN| S4
```

## Chặng 0 — Nhận kịch bản / tạo dự án (QUY_TRINH §0, `docs/NHAN_KICH_BAN.md`)
| Mục | Nội dung |
|---|---|
| Mục đích | tạo thư mục phim từ template với style, giọng, ngôn ngữ đã chốt |
| Vào | file kịch bản (thường ở ROOT), file style tùy chọn |
| Ra | thư mục `04...\NN. <Tên>/`, `film.json`, `style.json`, `PHIEU_PHIM.md`, `phieu_phim.json`, `06_Graphics/remotion` (junction node_modules) |
| Script | `doc.py intake <script> --save phieu.json` (chỉ đọc) → Claude viết Art Direction → `doc.py intake --check phieu.json` → `doc.py new --intake phieu.json` (`docpipe/intake.py`, `newproject.py`; Art Direction vào `gfx_skills.json` status proposal) |
| AI | session người dùng; 2 vòng AskUserQuestion (memory `film-intake-card`) — chặng duy nhất được hỏi |
| Xong khi | thư mục phim có đủ file template, style đặt |
| Lỗi | thiếu font → `doc.py fonts get`; giọng → `doc.py voices check <id>` |

## Chặng 1 — Kịch bản + giọng (QUY_TRINH §1–2) · Opus 5.5
| Mục | Nội dung |
|---|---|
| Đọc | `PHIEU_PHIM.md`, kịch bản, style, QUY_TRINH §0–2, `film.json` phim mẫu |
| Ra | `Narration.md`, `film.json` (sections, hold_after), `FACT_CHECK.md`, `01_Voice/lines/*` + `.words.json`, `01_Voice/narration.json`, `05_Renders/timeline.json` |
| Lệnh | `doc.py <prj> style set ...` (nếu brief), `voice`, `timeline`, `script` |
| Tool | AI33 (ElevenLabs/Vbee) TTS, faster-whisper (CUDA float16) |
| Bắt đầu | dự án đã tạo; HANDOVER rỗng |
| Xong khi | có `narration.json` và `timeline.json` |
| QA | số section `Narration.md` = `film.json sections` (voice dừng nếu lệch); fact-check |
| Lỗi/resume | voice bỏ qua dòng đã có file; chạy lại `voice [ids]` cho dòng hỏng |

## Chặng 2 — Hình (QUY_TRINH §3) · Sonnet 5.5
| Mục | Nội dung |
|---|---|
| Đọc | HANDOVER, `media_spec.py`, `narration.json` (id + câu), `docs/PICKER_SONNET.md` |
| Ra | `02_B-Roll/candidates/<set>/`, `picks.json`, `02_B-Roll/pexels|pixabay/*`, `03_Images/commons/*`, `sheets/usable.md` |
| Lệnh | `search <set>` (nền), `tools/mini_sheets.py`, `commons`, `pick`, `fetch`, `freesound` |
| AI | subagent Sonnet nhìn mini sheet (≤48 ô) và chọn; phiên chính không xem ảnh |
| Dự phòng | thiếu b-roll → clip AI Muse (MCP `muse`, chỉ trong app, tối đa 6/phim, 16:9→1080p); chạy đêm → `## Chờ người dùng` |
| Xong khi | `picks.json` đủ hình cho mọi khối; `usable.md` |
| Lỗi/resume | `seen.json` nhớ ứng viên đã xem; log ở `05_Renders/logs/` |

## Chặng 3 — Dựng (QUY_TRINH §4–8) · Sonnet 5.5 (có thể tách 3a/3b)
| Mục | Nội dung |
|---|---|
| Đọc | HANDOVER chặng 2, `narration.json`, `picks.json`, `docs/KE_HOACH_HINH.md`, `DO_HOA_V3.md`, style đồ họa trong `PHIEU_PHIM.md`, spec phim mẫu |
| Skill | `documentary-graphics` (+ gfx-*), `doc-gfx-styles`, `remotion-*`, `hyperframes*` khi cần |
| Lệnh (thứ tự) | `gen_template.py` → `script_template.md`; `lint` → `build` (timeline+overlays+edit); `overlays`; `gfx stills` (sheet `_review_N.jpg`) → `gfx`; `music make` / `music lib`; viết `audio_spec.py`; `audio final`; `premiere` (phim cũ: `review`) |
| Ra | `edit.json`, `overlays.json`, `06_Graphics/render/ov/*.mov`, `07_Audio/final_mix.wav`, `05_Renders/premiere/timeline[_vN].xml` + `audio/ links/ plates/ grade.cube narration.srt` |
| Đồ họa V3 (thêm) | chọn skill → `gfx_skills.json`; design planning (meta OV, `HERO_SPEC.md`, style frame); hero ở `src/custom/<Phim>.jsx`; QA khung; tùy chọn Job Manifest cho Lean Worker |
| Xong khi | `timeline*.xml` mới nhất parse minidom OK, 0 file thiếu |
| QA | `lint` gom mọi lỗi một lần; `gfxplan` mật độ (netflix-cold 1,8–3,0/phút, echo ≤0,15); `qa.js`/`qa_frames.mjs`; mix -14 LUFS |
| Lỗi | `music make` bị chặn ngân sách (`BUDGET:`, exit 2, chưa trừ credit) → `music lib`; Suno bị lọc → ghi Chờ người dùng; render chạy nền một lần, không poll |
| Resume | `gfx [ids]` chỉ render id cần; `gfx stills` chỉ still mới/đổi; output có hậu tố `.vN`, không ghi đè |

## Chặng 4 — Góp ý (QUY_TRINH §8–9, `TIMELINE_VA_BAI_HOC.md`) · Sonnet 5.5, mỗi vòng một session
| Mục | Nội dung |
|---|---|
| Vào | lời góp ý hoặc `.edl` marker (Resolve), `REVIEW_NOTES.md` |
| Lệnh | `notes <file.edl>` / `pull`, sửa spec, `build`, `premiere`/`review` |
| Ra | `timeline_vN.xml` mới; bản cũ giữ nguyên (không sửa trực tiếp trong NLE) |
| Xong khi | có `timeline_vN` mới |

## Ngoài chặng
- `render` / `patch` (§8b): render engine dự phòng — không dùng cho bản cuối.
- `qc` → `QC_REPORT.md`; `credits` → `CREDITS.md`.
- Chạy tự động: session điều phối (`chain`) và `tools/overnight.py` (`08. Chạy đêm/queue.json`), mỗi lượt một chặng, dòng cuối `STAGE_DONE` / `STAGE_BLOCKED: <lý do>`.

## Model theo chặng (memory `usage-saving-models`)
Chặng 1 + sửa engine: Opus 5.5. Chặng 2–4 + mọi subagent: Sonnet 5.5 (id đầy đủ; alias CLI `sonnet` = 5.0). Không đổi model giữa session (mất cache).
