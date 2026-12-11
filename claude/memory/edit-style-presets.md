---
name: edit-style-presets
description: "New films get a Film Direction Claude designs (04_Scripts_Code/style.json, status proposal->locked); the 4 presets are reference/compat only; graphics follow the Art Direction"
metadata:
  node_type: memory
  type: project
  originSessionId: 82d92324-9150-4643-b482-19c666e2ed37
  modified: 2026-12-09T11:00:00.000Z
---

History: on 2026-11-25 the pipeline got `styles/<name>.json` presets (netflix-cold, warm-vintage, clean-explainer, noir-crime), layered engine DEFAULTS <- style <- film.json; only netflix-cold was ever used in production.

On 2026-12-09 the user replaced fixed presets with **Adaptive Film Direction** for new films: Claude acts as the film director and designs each film's own style from the script (concept, visual identity, colour/contrast/saturation, pacing and shot length, shot selection, music, sound, transitions, emotional arc, climax and silence, per-chapter treatment). It is the film's own `04_Scripts_Code/style.json` (film.json `"style": "style.json"`), with `"status": "proposal" | "locked"` and `history`. Engine look keys must be stated explicitly (style.py `AESTHETIC`: grade, cut lengths, pauses, act card, duck, rules) because ctx.DEFAULTS still hold the old netflix-cold numbers for old films. `notes.chapters` is written guidance only: per-chapter LUT, cut length and music level in edit.py / premiere.py / audio.py are NOT implemented (user postponed it); never claim the engine applies them.

Graphics are separate: the Art Direction (`gfx_skills.json` with "status") owns palette, `design` tokens and fonts; order film style gfx < Art Direction < film.json gfx; no netflix-cold fallback (missing tokens = DESIGN_REQUEST, `doc.py <prj> gfx` stops). Locks: `doc.py <prj> style lock [gfx] [--note why]`; changes after a lock need a note (FILM_DIRECTION_CHANGED_AFTER_LOCK / GFX_CHANGED_AFTER_LOCK). Intake card key `film_direction` replaces `style` (preview section 0 of `<phieu>_art_direction.md`, no extra question). After this the user froze Film Intake and Film Direction (2026-12-09).

**Why:** each film should have its own style designed by Claude instead of one of four fixed presets.

**How to apply:** new films: write the Film Direction at intake (docs/NHAN_KICH_BAN.md) or at stage 1 if empty, lock it, and at every stage follow `doc.py <prj> style`. Keep the 4 presets for reference, when the user asks for one, and for old films; do not add new fixed presets. Old films (preset / no style / old-format gfx_skills.json) behave exactly as before. The density and music numbers in [[graphics-density]] and [[music-coverage]] are netflix-cold's only. See [[documentary-style-direction]], [[film-intake-card]], [[doc-pipeline-engine]].
