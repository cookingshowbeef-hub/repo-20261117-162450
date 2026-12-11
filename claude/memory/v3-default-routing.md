---
name: v3-default-routing
description: "V3 Native (08/12/2026) - new films draw graphics only with V3 families or custom compositions; no legacy; L1-L4; role fonts; fingerprinted design QA"
metadata:
  node_type: memory
  type: project
  originSessionId: d7bfa3f4-6c0f-43eb-b16b-8fa2e316a87c
  modified: 2026-12-08T11:33:15.001Z
---

On 08/12/2026 the user approved V3.0-rc2, then "V3 Native": V3 is the only graphics flow for new films. Legacy is kept only for compat and for restoring old films.

- New films have `film.json "gfx_routing": "v3"`. `doc.py overlays` routes every row to a V3 family or to the film's own `src/custom` composition. Old kind names (stat, end_text, quote, bars...) reach a family through `gfxplan.KIND_FAMILY`.
- There is no LEGACY_* state in v3. When nothing fits, the row is NEEDS_DESIGN, which is a design task, not a dead end.
- Levels: L1 functional (simple is fine), L2 adaptive, L3 scientific, L4 hero. L3/L4 are never minimal or wireframe by default. Texture and 3D are not forced, and G06 and Strokkur are not templates.
- Fonts by role: display, body, editorial and data. Each film chooses them deliberately; there is no implicit Jost, Georgia or Courier New.
- L3/L4 need a style frame and a design QA PASS. The QA is bound to a fingerprint. A design change makes it STALE_DESIGN_QA; a motion-only edit uses `job <id> --animation-only`. The gate blocks only the production MOV.
- Shared families are approved once, when they enter the registry. New heroes still need a style frame and QA.
- Old films without the key run in "compat" mode and stay exactly as before. The old components are in `templates/legacy_remotion`.

**Why:** a style like netflix-cold must not imply thin, minimal graphics. Recolouring or changing the font of an old component is not a design upgrade.

**How to apply:** never lower a graphic's level to skip the design requirements. Design QA is Claude's check; visual approval stays the user's. The work is on the local branches v3-rc2 and v3-native (not pushed, not merged into main).

Related: [[graphics-skill-library]], [[fonts-and-gfx-styles]], [[edit-style-presets]], [[graphics-density]].
