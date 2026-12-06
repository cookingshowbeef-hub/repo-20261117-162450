---
name: project-folder-voice-code
description: "New film folders are named from the voice order code, shortened to code, number, country, editor (Voice12216. 80. Uganda - Quỳnh)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1cb5ea29-1039-4a87-9dfd-76d85e60a9f1
  modified: 2026-12-03T03:00:52.149Z
---

From 2026-12-03 each new film's project folder is named after its voice order code, keeping only the code, number, country and the editor's name: "Voice12216. 80. Uganda - Tiếng Anh - Daniel - Steady Broadcaster - Quỳnh" → "Voice12216. 80. Uganda - Quỳnh". `doc.py new "<full voice code>" "TITLE"` shortens it itself (ctx.folder_name); later steps use `doc.py Voice12216 <step>`; file ids (output, Suno takes) use "Voice12216-uganda" (ctx.film_key).

**Why:** the user asked for it on 2026-12-03; the voice orders on Z: use the same code, so a film folder matches its order.

**How to apply:** ask for or take the voice order code when starting a film; old folders (01-10) keep their names. Related: [[project-4k-2997]], [[shared-sfx-library]], [[doc-pipeline-engine]]
