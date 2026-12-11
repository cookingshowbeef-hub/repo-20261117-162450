"""Measure a render command: wall time and peak memory of the whole process tree (node + its Chrome children).

  python tools/gfx_bench.py <label> <log.jsonl> -- <command ...>

Appends {label, seconds, peak_rss_mb, peak_procs, exit, cmd} to log.jsonl and prints it. Memory is sampled every 0.25 s
(the sum of RSS over the tree), so very short spikes can be missed: it is a comparison between engines, not an exact figure.
Needs psutil.
"""
import json, shutil, subprocess, sys, time

import psutil


def tree_rss(p):
    try:
        procs = [p] + p.children(recursive=True)
    except psutil.NoSuchProcess:
        return 0, 0
    total = 0
    for q in procs:
        try:
            total += q.memory_info().rss
        except psutil.Error:
            pass
    return total, len(procs)


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    if "--" not in a or len(a) < 4:
        sys.exit(__doc__)
    label, log, cmd = a[0], a[1], list(a[a.index("--") + 1:])
    if not cmd:
        sys.exit(__doc__)
    cmd[0] = shutil.which(cmd[0]) or cmd[0]
    t0 = time.time()
    proc = subprocess.Popen(cmd)
    ps = psutil.Process(proc.pid)
    peak = peakn = 0
    while proc.poll() is None:
        r, n = tree_rss(ps)
        peak, peakn = max(peak, r), max(peakn, n)
        time.sleep(0.25)
    row = {"label": label, "seconds": round(time.time() - t0, 1), "peak_rss_mb": round(peak / 2**20), "peak_procs": peakn,
           "exit": proc.returncode, "cmd": " ".join(cmd)[-200:]}
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(row, ensure_ascii=False))
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main(sys.argv[1:])
