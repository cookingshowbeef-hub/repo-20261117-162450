---
name: fonts-and-gfx-styles
description: Fonts named by the user are downloaded without asking (doc.py fonts get); graphics looks are referenced from 15 Lemo-Opuscar styles (skill doc-gfx-styles)
metadata:
  node_type: memory
  type: feedback
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-04T01:28:31.631Z
---

On 04/12/2026 the user asked that whenever they name a font, Claude finds and downloads it without asking first. The command is `doc.py <prj> fonts get "<Family>" [--slot]`. It searches the Fontsource catalogue and downloads full TTFs from github.com/google/fonts into 04_Scripts_Code/fonts. It writes film.json gfx.fonts.<slot>, plus gfx.fonts_vi.<slot> when the font has Vietnamese glyphs.

**Why:** the user wants graphics fonts set up with no back-and-forth.

**How to apply:**
- Only open-licence fonts can be downloaded. For a commercial font (Helvetica, Gotham, Futura...), use the free look-alike the command suggests and tell the user in one line.
- A Vietnamese film must use a font with Vietnamese glyphs. The command refuses others unless `--force` is given.
- For graphics looks, use the skill `doc-gfx-styles`: 15 documentary-fit styles from github.com/lemomo-ai/lemo-opuscar, fetched into ~/.docpipe/lemo-styles by tools/lemo_styles.py.
- Their STYLE.md files are CC BY-NC. Never copy them into the public engine repo; only adapt them into our own Remotion and style.json work.
- The user did not ask to install the full Lemo plugin.
- 07/12/2026: the user had the UVN pack (113 Vietnamese families, from Y:\Data Creator\Data_Binh\Fonts+Free Preset/font-uvn) installed in Windows (per-user) and in the private library ~/.docpipe/public/fonts (+FONTS.json; docpipe/style.py PUBLIC_DIRS reads it). Licence unknown: never put them in the public repo. Since 09/12/2026 the user's rule is to use no font whose commercial licence is unverified, so UVN fonts stay out of films until the user verifies them (`doc.py <prj> fonts check` fails them).

Related: [[edit-style-presets]], [[music-and-motion-tool-choices]].
