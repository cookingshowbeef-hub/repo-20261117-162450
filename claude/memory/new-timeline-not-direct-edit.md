---
name: new-timeline-not-direct-edit
description: Claude never edits inside Premiere/Resolve; every change ships as a new timeline_vN file and old timelines are kept
metadata:
  node_type: memory
  type: feedback
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-04T01:13:56.415Z
---

Claude does not edit the user's Resolve or Premiere projects directly. That rules out the davinci-resolve MCP, computer use, and `push` unless the user asks for it. Every change goes through the engine: fix the spec, then lint, build, and `review` (DaVinci Resolve `timeline.fcpxml` by default; `premiere` when `editor=premiere`). The engine (ctx.versioned) writes `timeline.fcpxml` (or `timeline.xml`) the first time, then `timeline_v2.fcpxml`, `_v3`... and never replaces or deletes an earlier one. The user decided this on 04/12/2026.

**Why:** editing directly costs a lot of tokens (one tool call or screenshot per action) and is unreliable. The user also wants every earlier timeline kept, because they may have imported or hand-edited it.

**How to apply:** after a rebuild, tell the user the new file name and note that their hand edits from the old timeline are not in it. Never delete or rename old timeline files. Shared media (graphic renders, HUD, LUT) is still refreshed in place. Related: [[premiere-for-new-films]], [[usage-saving-models]].
