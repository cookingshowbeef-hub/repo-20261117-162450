---
name: shared-sfx-library
description: "All sound effects live in one shared library on Z: (Sound effect AI); films never point into another film's folder"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1cb5ea29-1039-4a87-9dfd-76d85e60a9f1
  modified: 2026-12-03T02:59:04.030Z
---

Sound effects for every film live in `Z:\Content 1 - Data 1\06 - TÀI NGUYÊN KHÁC\Sound effect AI` (engine `ctx.SFX_LIBRARY`, setting `DOCPIPE_SFX`), with a `manifest.json` (Freesound id, author, licence, first film). `freesound get` downloads there; audio_spec uses `"fs:<name>"`; the Premiere XML points straight at the library. Set up 2026-12-03 with the 33 SFX gathered from films 01-08.

**Why:** the user handed a film folder to an editor on another machine and SFX were missing: films 04-10 pointed at SFX inside other films' `07_Audio/freesound`. The user chose one shared library; old films 01-10 are not to be fixed.

**How to apply:** check the library before downloading a new sound; never reference another film's folder (check_premiere_xml.py now fails on it). Related: [[premiere-original-sources]], [[project-4k-2997]]
