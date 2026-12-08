---
name: graphics-density
description: "Motion graphics that add to the script, not bare voice-over on footage; 2.5-3/min is a soft guide for netflix-cold, never a quota (2026-12-08)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7ee983ce-4097-40bb-ad30-b972c7a4ab37
  modified: 2026-11-13T00:52:08.820Z
---

The user rejected a Pagpag cut (Nov 2026) for being "mostly voice over on footage and image, barely any motion graphic that add to the script", comparing it with the Aral Sea V2 film, which carries about 45 on-screen graphics in 12 minutes: stat callouts, keyword slams, name tags, part title cards and data visuals.

**Why:** Netflix-doc craft for this channel means graphics carry information (numbers, definitions, lists, timelines, process steps), and a cut with only around 8 cards feels unedited.

**Target (user's choice, 2026-11-18): 2.5 to 3 graphics per minute**, which is 50–60 for a 20-minute film and about 70–80 for 27 minutes. Film 13 ran at 2.8 per minute. The Aral V2 rate of about 3.75 per minute is the reference ceiling, not the target.

**How to apply:** Plan a graphics pass alongside the edit at 2.5 to 3 per minute, each pinned to the spoken words. Use act title cards, stats, word lists, timelines, diagrams and quotes, with legible scrims. Pagpag's version is `overlay_spec.py`, then `overlay_pass.py`, then `render_ov.mjs`, then `apply_overlays.py`. See [[documentary-style-direction]] and [[music-and-motion-tool-choices]].

Since 2026-11-25 this rate is the `netflix-cold` default. A film on another style follows that style's `rules.gfx_per_min`, for example 1.8–2.5 for warm-vintage or 3–4 for clean-explainer. See [[edit-style-presets]].

**Soft guide, not a quota (user, 2026-12-08):** the per-minute rate is a direction that follows the film's content. Quality, explanatory value and fit with the footage come first; never add a graphic only to reach the number. `qc` reports the density without a FIX and `style check` warns softly; finished films are not reworked for it.
