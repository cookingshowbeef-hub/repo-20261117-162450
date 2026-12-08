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
- Since 08/12/2026 the engine does the mechanics: `doc.py <prj> muse gaps` (short stretches, after edit; `--handover` for runs without Muse), `muse add <raw> <name> --block K.. --prompt` (portrait refused, 1080p, check frames, log, 6-clip cap), `muse keep|drop`, `muse list`. The user asked for Muse to be part of the pipeline whenever real sources are not good enough.
- Only in app sessions that have the `muse_*` tools. Overnight runs disable MCP, so log the gap under `## Chờ người dùng` instead. If Muse is not logged in, do not log in for the user.
- Generic, atmospheric shots only. Never real people, named places, real events, or anything that looks like evidence. Keep the location rule.
- Prompt for 16:9. Drop 9:16 clips. Upscale 1280x720 to 1080p with ffmpeg (lanczos + light unsharp, no audio) into `02_B-Roll/muse/`.
- Check 3 frames of each clip before using it.
- At most 6 clips per film, each shown for 4 s or less. The code is `file:02_B-Roll/muse/<name>.mp4`.
- Log every clip in `muse_log.md`, and remind the user about YouTube's AI-content disclosure.
- Extra downloads go to `_raw/unused/`; never delete them.

Related: [[muse-mcp-setup]], [[render-1080-default]], [[sonnet-picks-broll]].
