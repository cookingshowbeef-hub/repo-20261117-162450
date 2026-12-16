---
name: film-intake-card
description: "A new script goes through the film card (doc.py intake), Claude's own Art Direction (semantic, not keywords), --check, then two AskUserQuestion rounds before any project is made"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-09T01:04:48.770Z
---

When the user sends a script, do not create the project yet. Follow docs/NHAN_KICH_BAN.md:

1. Run `doc.py intake <script> --save phieu.json`. Keywords only give candidates.
2. Read the script yourself and write `art_direction` in the card:
   - 7-part analysis;
   - film direction (Claude designs the film's own style; preset only if the user asks; key `film_direction`, 9 Dec 2026);
   - 1 primary and up to 2 secondary Graphics Skills, with status, and a `plan` for any skill that is not READY;
   - 0–3 references (only those that fit), a palette, and fonts for 4 roles chosen for the film's subject, with a verified commercial licence;
   - title, lower third, chapter and motion directions.
3. Run `doc.py intake --check phieu.json` until it reports 0 errors.
4. Show the card, the preview `phieu_art_direction.md` and the reference posters.
5. Ask two rounds:
   - round 1: language, Film Direction (approve / edit / a preset), Art Direction (approve all, or let stage 3 choose; edits typed in Other), run mode;
   - round 2: voice, title/folder + narration (keep/light), NAS B-Roll folder path (`nas_folders`, user pastes folder path in Other or chooses no NAS), cost.
6. Run `doc.py new --intake`. It writes the art direction into `gfx_skills.json` with `"status": "proposal"`. Stage 3 checks it against the footage, records changes, gets the fonts and runs `doc.py <prj> fonts check` (0 errors), then sets `locked`.

The lock covers identity (palette, fonts, the spirit of title / lower third / chapter, motion), not each graphic's layout. Primary and secondary skills set the direction but do not cap it: a graphic may load another skill (per_graphic). Title, lower third and chapter share the identity without repeating one composition. Long films need variety (data, maps, infographic, timeline, scientific visualization). The Sri Lanka direction approved on 09/12/2026 (docs/examples/ART_DIRECTION_SRI_LANKA.md) is an example only, never a preset.

Ask nothing after that.

**Why:**
- 3 Dec 2026: the user found the script-only flow vague.
- 4 Dec 2026: the user wanted film and graphics styles offered at this step.
- 9 Dec 2026: the user wants Claude to act as an Art Director from intake, not pick presets by keyword. Example: no LiDAR just because a script says "đền". The user also wants no implicit preset fonts, and a skill that is not READY must never pass silently as finished.

**How to apply:** follow the card's output and NHAN_KICH_BAN.md. Never write a second art-direction config: gfx_skills.json is the only one. Voices used by earlier films come first. See [[v3-default-routing]], [[stage-per-session]] and [[voice-mr-cu]].
