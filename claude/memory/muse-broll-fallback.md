---
name: muse-broll-fallback
description: "Stage 2 uses Muse AI clips as the last fallback when b-roll is short (generic shots only, 16:9 upscaled, max 6 per film)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-04T08:21:48.843Z
---

On 04/12/2026 the user approved Muse (Meta AI video) as the last step of stage 2. It is used only when stock, Commons and the footage vault still leave a block short of b-roll. The full rules are in docs/QUY_TRINH.md section 3, "Thiếu b-roll".

**Why:** some lines had no fitting real footage. The user accepted AI clips there despite the 720p source.

**How to apply:**
- Since 11/12/2026 Muse runs directly through the HN Muse REST API (`https://hnpaid.com`, key `HNMUSE_API_KEY` in `~/.docpipe/keys.env`, optional `HNMUSE_URL` in `settings.env`): `doc.py <prj> muse gaps`, `doc.py <prj> muse make <name> --block K.. --prompt "..." [--image f] [--no-wait]` (submits 16:9 video job, polls `/api/v1/jobs`, downloads raw MP4, refuses portrait, upscales to 1080p, writes 3 `_check` frames + `muse_log.md`, enforces 6-clip cap before charging), `muse get <name> <job_id> --block K..`, `muse jobs`, `muse add`, `muse keep|drop`, `muse list`.
- Works in all CLI sessions and `overnight.py` directly over HTTP REST (old `Muse-Chat-MCP` removed). If `HNMUSE_API_KEY` is missing or out of credits, run `muse gaps --handover` to log gaps under `## Chờ người dùng`.
- Generic, atmospheric shots only. Never real people, named places, real events, or anything that looks like evidence. Keep the location rule.
- Prompt for 16:9. Drop 9:16 clips. Upscale 1280x720 to 1080p with ffmpeg (lanczos + light unsharp, no audio) into `02_B-Roll/muse/`.
- Check 3 frames of each clip before using it.
- At most 6 clips per film, each shown for 4 s or less. The code is `file:02_B-Roll/muse/<name>.mp4`.
- Log every clip in `muse_log.md`, and remind the user about YouTube's AI-content disclosure.
- Extra downloads go to `_raw/unused/`; never delete them.

Related: [[render-1080-default]], [[sonnet-picks-broll]].
