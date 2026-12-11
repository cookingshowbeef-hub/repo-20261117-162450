"""Lean Graphics Worker: one graphic job in a separate `claude -p` run with a small context.

  python tools/lean_worker.py <prj> <id> --task "what to do" [--task-file f] [--model claude-sonnet-5-5]
         [--budget 3] [--rounds 2] [--profile lean|full] [--resume SESSION] [--dry]

The engine makes the manifest (`doc.py <prj> job <id>`, no AI); this script writes a short brief that names only the
files the job needs (manifest, the selected Graphics Skill, locked style, the component and its modules, style frame) and
inlines the relevant Motion Techniques; the worker edits, runs `doc.py runjob` (render, verify, QA, sheet; cache and
resume are the engine's), and answers with a short JSON. Its transcript goes to a log file, never to the director.
Profile lean: no MCP servers (--strict-mcp-config + empty config), 6 built-in tools, no skill listing. Profile full: the
account's normal setup (all MCP servers, all tools, skills), same task, model, permissions: only for benchmarks.
Permissions are not widened: reads and edits only inside the project folder and the skill folder (working dirs,
acceptEdits), Bash only for this job's doc.py job/runjob; anything else is denied (no prompt in -p).
input-eq = input + cache write x1.25 + cache read x0.1 + output x5 (as in docs/system/SYSTEM_STATUS.md).
"""
import argparse, json, os, re, shutil, subprocess, sys, time

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ENGINE)
from docpipe import ctx  # noqa: E402

SKILLS = os.path.join(os.path.expanduser("~"), ".claude", "skills")
MCP_EMPTY = os.path.join(os.path.expanduser("~"), ".docpipe", "worker", "mcp_empty.json")
LEAN_TOOLS = "Read,Glob,Grep,Bash,Edit,Write"


def skill_file(name):
    for p in (os.path.join(SKILLS, "documentary-graphics", "skills", name, "SKILL.md"), os.path.join(SKILLS, name, "SKILL.md")):
        if os.path.exists(p):
            return p


def techniques(eng):
    """registry entries for the techniques this graphic uses (else the primary skill's), trimmed to what a worker uses"""
    this = (eng.get("skill") or {}).get("this_graphic") or {}
    names = [re.split(r"[ (]", t.strip())[0] for t in this.get("techniques") or []]
    if not names:
        reg = json.load(open(os.path.join(SKILLS, "documentary-graphics", "SKILL_REGISTRY.json"), encoding="utf-8"))
        names = next((s.get("techniques", []) for s in reg["skills"] if s.get("id") == (eng.get("skill") or {}).get("primary")), [])
    tr = json.load(open(os.path.join(ENGINE, "docs", "TECHNIQUE_REGISTRY.json"), encoding="utf-8"))["techniques"]
    keep = ("id", "purpose", "impl", "limits", "qa")
    return [{k: t[k] for k in keep if k in t} for t in tr if t["id"] in names]


def quality_lines(q):
    """the level, its minimum and the forbidden shortcuts, as brief lines."""
    if not q:
        return "- (no quality contract: run doc.py <prj> job <id> again)"
    out = [f"- level L{q.get('level')} {q.get('level_name')} ({q.get('why')}); gate {q.get('gate')}",
           f"- minimum: {q.get('minimum')}"]
    if q.get("forbidden"):
        out.append("- never: " + "; ".join(q["forbidden"]))
    if q.get("design_checks"):
        out.append("- the result must still pass the design checks of the style frame: " + ", ".join(q["design_checks"])
                   + " (keep the approved style frame's composition, depth and detail; do not simplify it to finish faster)")
    out.append("- fonts: use the style's roles (display/body/editorial/data via style.js ROLE or the resolver), never a family name")
    if q.get("blocking"):
        out.append("- DESIGN STAGE (gate closed: " + "; ".join(x.split(":")[0] for x in q["blocking"]) + "): " + (q.get("design_task") or "")
                   + ". Do not call runjob for a MOV; deliver the style frame still and say what you checked.")
    return "\n".join(out)


def directing_lines(d):
    """what the graphic is for and how it meets the footage (manifest engine.directing): the worker designs toward this."""
    if not d:
        return "- (none in the manifest)"
    out = [f"- {k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in d.items() if k != "to_decide"]
    if d.get("to_decide"):
        out.append("- NOT DECIDED by the director: " + ", ".join(d["to_decide"]) + " -> put it in needs_decision, do not guess")
    out.append("- every beat shows something new; do not hold one composition and swap its text; do not cover the subject of the shot")
    return "\n".join(out)


def brief(P, gid, job, task, rounds):
    eng, cre = job["engine"], job.get("creative") or {}
    ab = lambda p: os.path.normpath(p if os.path.isabs(p) else P.p(p))
    sk = (eng.get("skill") or {}).get("primary")
    files = [("manifest (engine facts + creative decisions)", P.p("06_Graphics", "jobs", f"JOB_{gid}.json")),
             (f"Graphics Skill {sk}", skill_file(sk)),
             ("component to change", ab(eng["component"]))]
    if cre.get("style_frame") and os.path.exists(ab(cre["style_frame"])):
        files.append(("approved style frame (look at it, keep the look)", ab(cre["style_frame"])))
    other = [ab(s) for s in eng.get("sources", []) if ab(s) != ab(eng["component"])]
    lines = [f"# Graphics job {gid} (lean worker)", "", "## Task", task.strip(), "",
             "## Directing (what the viewer must see)", directing_lines(eng.get("directing")), "",
             "## Read these (nothing else unless one of them points to it)"]
    lines += [f"- {k}: {v}" for k, v in files if v]
    lines += ["- modules the component imports (open only the function you need): " + "; ".join(other),
              f"- locked style: manifest engine.locked_style (src/style.json); do not change palette or fonts",
              f"- film direction (when the manifest has locked_style.film_direction): keep the graphic in harmony with its look and this"
              f" chapter's treatment; it never overrides the Art Direction", "",
              "## Quality contract (manifest \"quality\"; the gate is the engine's)", quality_lines(job.get("quality") or {}), "",
              "## Motion techniques for this graphic", json.dumps(techniques(eng), ensure_ascii=False, indent=0), "",
              "## How to run",
              f"- fast design & QA check (~4s, cached bundle + real B-roll composite + styleframe): `python \"{os.path.join(ENGINE, 'doc.py')}\" \"{P.root}\" checkgfx {gid}`",
              f"- full render + verify + QA + sheet: `python \"{os.path.join(ENGINE, 'doc.py')}\" \"{P.root}\" runjob {gid}`"
              " (blocks until done; never poll; it skips what is already done for the same inputs and writes .vN on change)",
              f"- if you change creative decisions, edit 06_Graphics/jobs/{gid}.creative.json, then "
              f"`python \"{os.path.join(ENGINE, 'doc.py')}\" \"{P.root}\" job {gid}` (locked cues stay)",
              f"- QA frames and contact sheet: the paths runjob prints; look at the sheet before you call it done",
              "", "## Rules",
              f"- at most {rounds} render rounds; edit only the component (and the creative.json); no other film files, engine, assets, voice",
              "- do not read docs, memory, audit history or the rest of the engine; no subagents; no AI for what a command does",
              "- word timing comes from the manifest (cues_s, cue_detail, narration words); keep locked cues",
              "- technical result is the runner's (TECHNICAL_PASS only after QA); visual approval stays PENDING (the person decides)",
              f"- the runner writes 06_Graphics/jobs/{gid}.result.json (render, QA, sheet, preview, version): do not restate it",
              "- answer ONLY with one JSON object, no prose: {\"status\":\"DONE|FAILED|BLOCKED\",\"renders\":N,\"rounds\":N,"
              "\"changes\":[\"...\"],\"open_issues\":[\"...\"],\"needs_decision\":[\"...\"]} (under 150 words); needs_decision only for"
              " a creative choice, a permission, or a blocker outside this job - otherwise []"]
    path = P.p("06_Graphics", "jobs", f"{gid}.brief.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return path


def summarize(stream):
    ev = [json.loads(l) for l in open(stream, encoding="utf-8") if l.strip().startswith("{")]
    init = next((e for e in ev if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    calls = [c for e in ev if e.get("type") == "assistant" for c in (e.get("message") or {}).get("content", []) if c.get("type") == "tool_use"]
    u = res.get("usage") or {}
    tok = {"input": u.get("input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
           "cache_read": u.get("cache_read_input_tokens", 0), "output": u.get("output_tokens", 0)}
    tok["input_eq"] = round(tok["input"] + 1.25 * tok["cache_write"] + 0.1 * tok["cache_read"] + 5 * tok["output"])
    first = next((e for e in ev if e.get("type") == "assistant"), {})
    fu = (first.get("message") or {}).get("usage") or {}
    return {"model": init.get("model"), "models_used": list((res.get("modelUsage") or {}).keys()),
            "tools": len(init.get("tools") or []), "mcp_servers": [m.get("name") for m in init.get("mcp_servers") or []],
            "skills_listed": len(init.get("skills") or []),
            "base_context": fu.get("input_tokens", 0) + fu.get("cache_creation_input_tokens", 0) + fu.get("cache_read_input_tokens", 0),
            "tokens": tok, "api_calls": sum(1 for e in ev if e.get("type") == "assistant" and e.get("message", {}).get("stop_reason") is not None) or res.get("num_turns"),
            "turns": res.get("num_turns"), "seconds": round((res.get("duration_ms") or 0) / 1000, 1), "cost_usd_eq": res.get("total_cost_usd"),
            "renders_called": sum(1 for c in calls if c.get("name") == "Bash" and " runjob " in json.dumps(c.get("input"))),
            "edits": sum(1 for c in calls if c.get("name") in ("Edit", "Write")),
            "denied": res.get("permission_denials") or [], "session_id": res.get("session_id"),
            "is_error": res.get("is_error"), "result": res.get("result")}


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("prj"); a.add_argument("gid")
    a.add_argument("--task"); a.add_argument("--task-file")
    a.add_argument("--model", default="claude-sonnet-5-5")
    a.add_argument("--budget", default="3")
    a.add_argument("--rounds", type=int, default=2)
    a.add_argument("--profile", choices=("lean", "full"), default="lean")
    a.add_argument("--resume"); a.add_argument("--dry", action="store_true")
    o = a.parse_args(argv)
    from doc import find as find_prj
    P = ctx.Project(find_prj(o.prj))
    task = open(o.task_file, encoding="utf-8").read() if o.task_file else o.task
    if not task and not o.resume:
        sys.exit("--task or --task-file needed")
    mk = subprocess.run([sys.executable, os.path.join(ENGINE, "doc.py"), P.root, "job", o.gid], capture_output=True, text=True, encoding="utf-8")
    print(mk.stdout.strip().splitlines()[-1] if mk.stdout.strip() else mk.stderr.strip()[-400:])
    if mk.returncode:
        sys.exit("manifest has missing data: fix it before the worker runs")
    job = json.load(open(P.p("06_Graphics", "jobs", f"JOB_{o.gid}.json"), encoding="utf-8"))
    bp = brief(P, o.gid, job, task or "", o.rounds)
    prompt = (f"Continue the graphics job {o.gid}; the brief is {bp}." if o.resume else
              f"Do the graphics job described in {bp}. Read the brief first.")
    doc = os.path.join(ENGINE, "doc.py")
    claude_bin = shutil.which("claude") or "claude"
    cmd = [claude_bin, "-p", prompt, "--model", o.model, "--output-format", "stream-json", "--verbose",
           "--max-budget-usd", str(o.budget), "--permission-mode", "acceptEdits",
           "--add-dir", os.path.dirname(skill_file(job["engine"]["skill"]["primary"]) or SKILLS),
           "--allowedTools", f'Bash(python "{doc}" "{P.root}" checkgfx {o.gid}*)',
           f'Bash(python "{doc}" "{P.root}" runjob {o.gid}*)',
           f'Bash(python "{doc}" "{P.root}" job {o.gid}*)']
    if o.profile == "lean":
        if not os.path.isfile(MCP_EMPTY):
            os.makedirs(os.path.dirname(MCP_EMPTY), exist_ok=True)
            json.dump({"mcpServers": {}}, open(MCP_EMPTY, "w", encoding="utf-8"))
        cmd += ["--strict-mcp-config", "--mcp-config", MCP_EMPTY, "--tools", LEAN_TOOLS, "--disable-slash-commands"]
    if o.resume:
        cmd += ["--resume", o.resume]
    print("brief:", bp)
    if o.dry:
        print(" ".join(f'"{c}"' if " " in c else c for c in cmd)); return
    logs = P.p("06_Graphics", "jobs", "logs"); os.makedirs(logs, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    stream = os.path.join(logs, f"{o.gid}_worker_{o.profile}_{stamp}.jsonl")
    t0 = time.time()
    with open(stream, "w", encoding="utf-8") as f:
        env = dict(os.environ, BASH_DEFAULT_TIMEOUT_MS="1200000", BASH_MAX_TIMEOUT_MS="1800000")  # a render blocks, no polling
        subprocess.run(cmd, cwd=P.root, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", env=env)
    s = summarize(stream)
    s.update(profile=o.profile, wall_seconds=round(time.time() - t0, 1), brief=bp, stream=stream)
    st = P.p("06_Graphics", "jobs", f"{o.gid}.state.json")
    if os.path.exists(st):
        s["engine_state"] = {k: json.load(open(st, encoding="utf-8")).get(k) for k in ("technical", "version", "last")}
    out = stream[:-6] + ".json"
    json.dump(s, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    d = director_result(P, o.gid, s, out)
    print(json.dumps(d, ensure_ascii=False, indent=1))


def worker_json(text):
    """the worker's final JSON (whole, never cut); None when it answered something else"""
    if not text:
        return None
    dec = json.JSONDecoder()
    last = None
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
            if isinstance(obj, dict):
                last = obj
        except ValueError:
            continue
    return last


def director_result(P, gid, s, log_json):
    """06_Graphics/jobs/<id>.director.json: the fixed-shape answer the director reads in full. Facts come from the engine's
    <id>.result.json (the runner), the worker adds only what it changed and what it could not decide."""
    rp = P.p("06_Graphics", "jobs", f"{gid}.result.json")
    eng = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
    w = worker_json(s.get("result")) or {}
    block = list(eng.get("blocking_issues") or [])
    if not eng:
        block.append("the runner wrote no result.json: runjob did not run or crashed")
    if s.get("is_error") or not w:
        block.append("worker ended without its JSON answer (" + ("error" if s.get("is_error") else "no JSON") + "): see " + os.path.basename(s["stream"]))
    if s.get("denied"):
        block.append(f"permission denied {len(s['denied'])}x: " + ", ".join(sorted({x.get('tool_name', '?') for x in s['denied']})))
    ask = list(w.get("needs_decision") or []) + ([b for b in block if b.startswith("permission")])
    d = {"graphic_id": gid,
         "render_status": eng.get("render_status", "NOT_RUN"), "technical_qa": eng.get("technical_qa", "NOT_RUN"),
         "contact_sheet": eng.get("contact_sheet", "NOT_RUN"), "preview": eng.get("preview", "NOT_RUN"),
         "visual_approval": "PENDING", "output_version": eng.get("output_version"), "output": eng.get("output"),
         "contact_sheet_files": eng.get("contact_sheet_files") or [],
         "blocking_issues": block, "warnings": list(eng.get("warnings") or []) + list(w.get("open_issues") or []),
         "next_action": ("ask the person: " + "; ".join(ask)) if ask else
                        (eng.get("next_action") if not block else "director: send the worker another round with the blocking issues"
                         if eng.get("render_status") != "NOT_RUN" else "director: check the job/manifest, then run the worker again"),
         "ask_person": bool(ask),
         "worker": {"status": w.get("status"), "renders": w.get("renders"), "rounds": w.get("rounds"), "changes": w.get("changes") or []},
         "cost": {"model": s.get("model"), "tokens": s.get("tokens"), "api_calls": s.get("api_calls"), "seconds": s.get("seconds")},
         "logs": {"worker": log_json, "runner": eng.get("log")}}
    json.dump(d, open(P.p("06_Graphics", "jobs", f"{gid}.director.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


if __name__ == "__main__":
    main()
