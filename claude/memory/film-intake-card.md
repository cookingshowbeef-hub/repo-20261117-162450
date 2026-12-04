---
name: film-intake-card
description: A new script always goes through the film card (doc.py intake) and two AskUserQuestion rounds before any project is made
metadata:
  type: feedback
---

When the user sends a script, do not create the project yet. Run `doc.py intake <script> --save phieu.json`, show the card, then ask in two AskUserQuestion rounds: (1) language, style, narration keep/light, run mode now/chain/overnight; (2) AI33 voice id, title/folder, paid stock, music budget. Then `doc.py new --intake phieu.json`. Ask nothing after that.

**Why:** the user found the script-only flow vague (3 Dec 2026). They want a standard intake where Claude asks for language, voice (AI33 id), style and similar before starting.

**How to apply:** the full procedure is in the doc-pipeline SKILL.md section "Nhận kịch bản". Voices used by earlier films come first in the voice options. Some of those ids are missing from AI33's public list but still work. See [[stage-per-session]] and [[voice-mr-cu]].
