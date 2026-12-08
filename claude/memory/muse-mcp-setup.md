---
name: muse-mcp-setup
description: "Muse-Chat-MCP (Meta Muse video gen via Chrome) installed patched in ~/.docpipe; clips are 10s ~704x1248, below 1080p"
metadata:
  node_type: memory
  type: reference
  originSessionId: b64924aa-4b65-4fdc-a1bc-dc59e0a70a54
  modified: 2026-11-30T01:07:15.273Z
---

Muse-Chat-MCP (github.com/duclm1x1/Muse-Chat-MCP, commit 6c00e8c) installed 2026-11-30 at `C:\Users\Admin\.docpipe\muse-chat-mcp`, registered as MCP server `muse` (local scope, this project). Node.js LTS installed via winget for it.

Local patches (re-apply if ever updated with git pull):
- muse-server.mjs: OpenAI shim on :8787 OFF by default — it has no auth + CORS `*` (any website could drive Muse, attach local files, write files). Config also sets MUSE_SHIM_PORT=0.
- muse-driver.mjs: removed the two flags that hide automation from Meta (AutomationControlled / --enable-automation). Don't restore them.

Muse output: fixed 10s clips, 24fps, h264+aac, links expire ~2 days. Tested 2026-11-30: a prompt for an aerial landscape gave 1280x720 16:9 (so not only 9:16 ~704x1248 as the author said), still below 1080p ([[render-1080-default]]); vidIQ generate_video gives 1080p. Generation took ~2 min; muse_chat returns the text reply before the video shows up — wait, then muse_read_chat to see the media message.
Gotchas: `new_thread: true` did NOT open a new thread (prompt landed in the main chat, which holds old otter clips etc.). `muse_media download:true` downloads EVERY media message in the chat, not just the latest — match the blob ids from the last muse_read_chat message and move the rest to `_raw/unused/` (don't delete). Used as the stage-2 fallback: [[muse-broll-fallback]].
Login profile (Meta cookies) lives in `.muse-profile` there — never copy into the public engine repo ([[engine-github-repo]]).
