"""Measure how far the music sits under the voice, line by line, from stems (not file LUFS).

    python tools/music_under_voice.py "<project folder>" [target_db=15]

Mixes stems from 07_Audio/audio_plan.json (run `doc.py <prj> audio final` first) into a temp folder, then prints
voice-minus-music RMS for each narration line and the gain change that would bring it to the target.
Edit the per-segment gains in audio_spec.py by that amount, re-run `audio final`, measure again (films 04-05).
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from docpipe import audio  # noqa: E402
from docpipe.ctx import Project  # noqa: E402

SR = 8000


def load(path):
    r = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True).stdout
    return np.frombuffer(r, np.float32)


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main(prj, target=15.0):
    P = Project(os.path.abspath(prj))
    st = tempfile.mkdtemp(prefix="stems_")
    audio.mix(P, json.load(open(P.p("07_Audio", "audio_plan.json"), encoding="utf-8")), stems=st)
    v, m = load(os.path.join(st, "voice.wav")), load(os.path.join(st, "music.wav"))
    lines = json.load(open(P.p("05_Renders", "timeline.json"), encoding="utf-8"))["lines"]
    for ln in lines:
        i, j = int(ln["start"] * SR), int(ln["end"] * SR)
        diff = db(v[i:j]) - db(m[i:j])
        print(f"{ln['id']:8s} {ln['start']:7.2f}-{ln['end']:7.2f}  music {diff:5.1f} dB under voice  "
              f"(gain {diff - target:+.1f} dB for {target:g})")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 15.0)
