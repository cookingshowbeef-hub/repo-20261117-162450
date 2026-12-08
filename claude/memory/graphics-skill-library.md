---
name: graphics-skill-library
description: "Documentary graphics = router skill documentary-graphics + 8 gfx-* capability skills; read SKILL_REGISTRY.json first, persist choice in gfx_skills.json"
metadata:
  node_type: memory
  type: project
  originSessionId: 58ced0bb-19c9-4614-85a1-7b437aabcfdc
  modified: 2026-12-07T07:33:37.156Z
---

Since 2026-12-07 graphics design for films goes through skill `documentary-graphics` (ENGINE/claude/skills/documentary-graphics, installed in ~/.claude/skills). It routes a script to 1 primary + ≤2 secondary of 8 skills (gfx-cinematic-cutaway, -geospatial, -rich-editorial, -projection-diorama, -scientific-mechanism, -scientific-atlas, -archival-investigation, -macro-micro). Skills are capability sets, not layouts; statuses honest (READY / EXPERIMENTAL / NOT_IMPLEMENTED). Engine kits: templates/remotion/src/lib/{gkit,tkit,mkit,texkit}.jsx; techniques in docs/TECHNIQUE_REGISTRY.json; tools in TOOL_REGISTRY.json.

**Why:** user wants preinstalled design capabilities + creative freedom + low token overhead; no default minimalist/netflix-cold/Jakarta look.

**How to apply:** read SKILL_REGISTRY.json, then only the chosen skills' SKILL.md; write `04_Scripts_Code/gfx_skills.json` and point HANDOVER.md to it so later stages keep the style. Lemo STYLE.md (CC BY-NC) never copied into the public repo. Related: [[fonts-and-gfx-styles]], [[edit-style-presets]], [[stage-per-session]].
