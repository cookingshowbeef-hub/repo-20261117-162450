"""Overnight run: take films from a queue, one after another, through stages 1 -> 2 -> 3a -> 3b, each stage a separate `claude -p` session.

  python tools/overnight.py                 run the queue (default: <documentary>/08. Chạy đêm - Overnight/queue.json)
  python tools/overnight.py <queue.json>    run another queue
  python tools/overnight.py --dry-run       check the queue and print the plan; calls nothing, creates nothing

Fill queue.json before bed (a first run with no queue writes a template there). Every decision goes in the queue, so nothing has
to be asked at night: `claude -p` cannot stop to ask anyway. Per film, per stage:
  - stage 1 of a new film: `doc.py new --intake` first, then the stage session;
  - the session follows the doc-pipeline skill for that one stage and ends with STAGE_DONE or STAGE_BLOCKED: <why>;
  - done = STAGE_DONE and the stage's output files written during this run; blocked or missing outputs -> the film stops there,
    the next film starts;
  - usage limit -> wait until it resets (from the message, else 30 min) and resume the same session; API hiccup -> wait 5 min, resume.
Model per stage (saves usage: Sonnet costs ~2.5-5x less than Opus): stage 3a (graphics directing, parallel subagent coding & visual QA) -> opus;
stages 1, 2 and 3b -> sonnet (Stage 1 writes Narration/voice/timeline from an already-approved Film Direction). "model" in the queue: one name for every stage, or {"1": ..., "2": ..., "3a": ..., "3b": ...}; missing -> STAGE_MODEL.
Progress is kept in state.json beside the queue, so running the script again skips stages already done.
The machine is kept awake while it runs (SetThreadExecutionState, no change to Windows power settings).
Morning: overnight_report.md beside the queue (per film: stage reached, time, "## Chờ người dùng" from its HANDOVER.md);
each session's output in logs/.
"""
import ctypes, datetime, glob, json, os, re, shutil, subprocess, sys, time, uuid

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ENGINE)
from docpipe.ctx import PROJECTS, DOC_ROOT, setting  # noqa: E402

QUEUE_DIR = setting("DOCPIPE_OVERNIGHT") or os.path.join(DOC_ROOT, "08. Chạy đêm - Overnight")
STAGES = {"1": "Kịch bản + giọng", "2": "Hình", "3a": "Đồ họa", "3b": "Dựng", "3": "Dựng (gộp)"}
STAGE_MODEL = {
    "1": "claude-sonnet-5-5",
    "2": "claude-sonnet-5-5",
    "3a": "claude-opus-5-5",
    "3b": "claude-sonnet-5-5",
    "3": "claude-sonnet-5-5",
}  # full ids: CLI aliases opus/sonnet still point to 5.0
OUTPUTS = {
    "1": ["01_Voice/narration.json", "05_Renders/timeline.json"],
    "2": ["02_B-Roll/candidates/picks.json"],
    "3a": ["05_Renders/overlays.json", "06_Graphics/render/ov/*.mov"],
}
ALLOWED = ["Bash", "PowerShell", "Read", "Write", "Edit", "MultiEdit", "Glob", "Grep", "Agent", "Task", "Skill",
           "WebSearch", "WebFetch", "TodoWrite", "NotebookEdit"]
LIMIT = re.compile(r"usage limit|limit reached|hit your limit|reached your limit|out of (extra )?usage", re.I)
TRANSIENT = re.compile(r"overloaded|\b529\b|\b5\d\d\b.*error|api error|ECONNRESET|ETIMEDOUT|socket hang up|network", re.I)
AUTH = re.compile(r"not logged in|please run /login|invalid api key|authentication_error|oauth token (has )?expired", re.I)
MAX_WAIT_H = 12                     # give a stage up after this much waiting for limits
TEMPLATE = {
    "_help": "Mỗi phim một mục trong films, chạy lần lượt từ trên xuống. Cách tốt nhất: intake = phiếu phim đã trả lời "
             "(doc.py intake <kịch bản> --save ..., Claude hỏi bạn rồi ghi vào). Không có phiếu: script (+ title, voice, speed, "
             "language, style (chỉ khi muốn một preset; bỏ trống = Claude tự thiết kế Film Direction)... tùy chọn; bỏ trống thì engine đoán như phiếu phim: giọng = giọng phim gần nhất cùng ngôn ngữ). "
             "Phim đã có: project (số hoặc tên thư mục) + stages (ví dụ [2, 3]). note: lời dặn thêm cho Claude. "
             "model: một tên cho mọi chặng (claude-opus-5-5 / claude-sonnet-5-5 / claude-haiku-5-5) hoặc theo chặng {\"1\": ..., \"2\": ..., \"3\": ...}. "
             "Chạy: python tools/overnight.py --dry-run, rồi python tools/overnight.py",
    "defaults": {"style": None, "paid_stock": False, "stages": ["1", "2", "3a", "3b"],
                 "model": {"1": "claude-sonnet-5-5", "2": "claude-sonnet-5-5", "3a": "claude-opus-5-5", "3b": "claude-sonnet-5-5"}, "stage_timeout_h": 4, "use_mcp": False},
    "films": [
        {"intake": os.path.join(QUEUE_DIR, "phieu", "ten_phim.json")},
        {"script": os.path.join(DOC_ROOT, "ten_kich_ban.txt"), "title": "", "voice": "", "speed": None, "language": "", "note": ""},
    ],
}


# ---------------------------------------------------------------- helpers

def now():
    return datetime.datetime.now()


def stamp(t=None):
    return (t or now()).strftime("%d/%m %H:%M")


def log(msg):
    print(f"[{stamp()}] {msg}", flush=True)


def keep_awake(on):
    if os.name == "nt":                          # ES_CONTINUOUS | ES_SYSTEM_REQUIRED while on; ES_CONTINUOUS alone clears it
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))


def load_json(path, default):
    return json.load(open(path, encoding="utf-8-sig")) if os.path.exists(path) else default


def save_json(path, data):
    tmp = path + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def slug(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return "_".join(re.findall(r"[a-z0-9]+", t))[:40] or "film"


def next_number():
    nums = [int(m.group(1)) for d in os.listdir(PROJECTS) if (m := re.match(r"(\d+)\.", d))]
    return max(nums, default=0) + 1


def find_project(name):
    name = str(name)
    if os.path.isdir(name):
        return name
    hits = [d for d in os.listdir(PROJECTS) if d == name or d.startswith(name + ".") or d.startswith(name + " ")]
    return os.path.join(PROJECTS, hits[0]) if len(hits) == 1 else None


def outputs(project, stage):
    stage = str(stage).lower()
    if stage in OUTPUTS:
        return OUTPUTS[stage]
    cfg = load_json(os.path.join(project, "04_Scripts_Code", "film.json"), {})
    # the engine never replaces a timeline: a rebuild writes timeline_v2.fcpxml / timeline_v2.xml etc., so any version counts
    return ["05_Renders/premiere/timeline*.xml"] if cfg.get("editor", "resolve") == "premiere" else ["05_Renders/review/timeline*.fcpxml"]


def fresh_outputs(project, stage, since):
    """the stage's output files that are missing or older than `since` (empty list = all written in this run)."""
    stage = str(stage).lower()
    if stage == "3a":
        ov_p = os.path.join(project, "05_Renders", "overlays.json")
        if not os.path.isfile(ov_p) or os.path.getmtime(ov_p) < since - 60:
            return ["05_Renders/overlays.json"]
        ovs = load_json(ov_p, []) or []
        ov_dir = os.path.join(project, "06_Graphics", "render", "ov")
        miss_ids = [
            o["id"] for o in ovs if o.get("id")
            and not glob.glob(os.path.join(glob.escape(ov_dir), f"{o['id']}_*.mov"))
        ]
        return [f"06_Graphics/render/ov/{gid}_*.mov" for gid in miss_ids]
    bad = []
    for rel in outputs(project, stage):
        hits = glob.glob(os.path.join(glob.escape(project), *rel.split("/")))
        if not hits or max(map(os.path.getmtime, hits)) < since - 60:
            bad.append(rel)
    return bad


class Abort(Exception):
    """a problem no later film would get past (the CLI is signed out): stop the whole run."""


def logged_in():
    try:
        r = subprocess.run([shutil.which("claude"), "auth", "status"], capture_output=True, text=True, timeout=60)
        return bool(json.loads(r.stdout).get("loggedIn"))
    except Exception:
        return True                                 # cannot tell: let the first stage say so


def waiting_items(project):
    """the "## Chờ người dùng" section of the project's HANDOVER.md."""
    p = os.path.join(project or "", "05_Renders", "HANDOVER.md")
    if not project or not os.path.exists(p):
        return ""
    m = re.search(r"^##\s*Chờ người dùng\s*\n(.*?)(?=^##\s|\Z)", open(p, encoding="utf-8").read(), re.M | re.S)
    return m.group(1).strip() if m else ""


def marker(text):
    """STAGE_DONE / STAGE_BLOCKED: ... from the last lines of the answer (markdown bold or backticks around it are fine)."""
    for line in reversed(text.strip().splitlines()[-6:]):
        m = re.match(r"(STAGE_DONE|STAGE_BLOCKED\b.*)$", line.strip().strip("*`_ >-").strip())
        if m:
            return m.group(1).rstrip("*`_ ")
    return ""


def limit_wait(text):
    """seconds to wait for a usage limit, from the message when it says when it resets."""
    m = re.search(r"\|(\d{10})\b", text)
    if m:
        return max(60, int(m.group(1)) - time.time() + 120)
    m = re.search(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d\d))?\s*([ap]m)", text, re.I)
    if m:
        h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
        t = now().replace(hour=h, minute=int(m.group(2) or 0), second=0, microsecond=0)
        if t <= now():
            t += datetime.timedelta(days=1)
        return (t - now()).total_seconds() + 120
    return 30 * 60


# ---------------------------------------------------------------- the queue

def films(queue):
    d = queue.get("defaults") or {}
    out = []
    for i, f in enumerate(queue.get("films") or [], 1):
        card, err = {}, ""
        if f.get("intake"):
            try:
                card = json.load(open(f["intake"], encoding="utf-8-sig"))
            except (OSError, ValueError) as e:
                err = f"intake {f['intake']!r}: {type(e).__name__}"
        f = {**{k: v for k, v in card.items() if k != "voice"},
             "voice": (card.get("voice") or {}).get("id"), "speed": (card.get("voice") or {}).get("speed"),
             **{k: v for k, v in f.items() if v not in (None, "")}}
        g = lambda k, dflt=None: f.get(k) if f.get(k) not in (None, "") else d.get(k, dflt)
        film = dict(n=i, script=f.get("script") or "", title=f.get("title") or "", folder=f.get("folder") or "",
                    project=str(f.get("project") or ""), style=g("style"), language=g("language"),
                    voice=g("voice"), speed=g("speed"), music_budget=g("music_budget"), narration=g("narration", "keep"),
                    visual_notes=g("visual_notes"), gfx_styles=g("gfx_styles"), art_direction=f.get("art_direction"), film_direction=f.get("film_direction"),
                    nas_folders=g("nas_folders"), paid_stock=bool(g("paid_stock", False)),
                    stages=[str(s).strip().lower() for s in g("stages", ["1", "2", "3a", "3b"])], model=g("model"),
                    timeout=float(g("stage_timeout_h", 4)) * 3600, use_mcp=bool(g("use_mcp", False)),
                    note=f.get("note") or "", intake=f.get("intake") or "", error=err)
        # state key: the same script may be queued twice (another language or title), so those are part of it
        film["key"] = film["project"] or film["intake"] or "|".join([film["script"], film["title"], film["language"] or ""])
        out.append(film)
    return out


def check(film):
    """problems that stop this film before anything runs."""
    p = [film["error"]] if film.get("error") else []
    if film["project"]:
        if not find_project(film["project"]):
            p.append(f"project {film['project']!r}: không tìm thấy (hoặc trùng nhiều thư mục) trong {PROJECTS}")
    else:
        if not film["script"] or not os.path.isfile(film["script"]):
            p.append(f"script {film['script']!r}: không có file")
        if film["title"] == "FILM TITLE":
            p.append("title: còn chữ mẫu FILM TITLE (bỏ trống để engine lấy dòng đầu kịch bản)")
        if "1" not in film["stages"]:
            p.append("phim mới phải có chặng 1 trong stages")
    if [s for s in film["stages"] if s not in STAGES]:
        p.append(f"stages {film['stages']}: chỉ chạy được 1, 2, 3a, 3b (hoặc 3 cho phim cũ; chặng 4 cần người dùng xem phim)")
    if not shutil.which("claude"):
        p.append("không thấy lệnh claude (Claude Code CLI) trong PATH")
    return p


# ---------------------------------------------------------------- one stage

def brief(film, project, stage):
    prj = os.path.basename(project)
    lines = [
        "Dùng skill doc-pipeline. Đây là lượt chạy đêm tự động (tools/overnight.py): không có người dùng trực máy.",
        "- Không hỏi gì, không dùng AskUserQuestion, không mở hay đề xuất session mới, không chờ xác nhận.",
        "- Việc cần người dùng: chọn cách an toàn, không xóa file, không tiêu tiền ngoài credit giọng và credit AI33 cho nhạc "
        "(`music make` tự chặn theo ngân sách); ghi việc đó vào mục \"## Chờ người dùng\" của 05_Renders/HANDOVER.md rồi làm tiếp.",
        f"- Stock trả phí: {'được dùng' if film['paid_stock'] else 'không dùng'}. Không render phim cuối bằng ffmpeg.",
        "- Tiết kiệm token: trả lời ngắn, không nhắc lại nội dung file hay output lệnh, chỉ đọc phần file cần dùng; "
        "subagent mỗi con một việc, model sonnet (haiku nếu việc đơn giản), xong là trả kết quả.",
        "",
        f"Phim: {project}",
        f"Lệnh engine chạy từ thư mục engine: python doc.py \"{prj}\" ...",
        f"Làm CHẶNG {stage} ({STAGES[stage]}) theo bảng \"Một chặng = một session\" trong skill, rồi dừng; không làm chặng sau.",
        "Chỉ đọc 05_Renders/HANDOVER.md (nếu có) và các file ở cột \"Đọc\" của chặng này.",
    ]
    stage = str(stage).lower()
    if stage == "1" and not film["project"]:
        lines += [f"Dự án vừa được tạo bằng `doc.py new --intake` từ kịch bản: {film['script']}",
                  "Quyết định của người dùng (ngôn ngữ, giọng, Film Direction, lời dẫn giữ nguyên hay sửa nhẹ, chỉ dẫn hình, stock, ngân sách nhạc) "
                  "đã ghi trong 04_Scripts_Code/PHIEU_PHIM.md và 05_Renders/HANDOVER.md; làm đúng theo đó, không đổi.",
                  "Film Direction: nếu 04_Scripts_Code/style.json còn trống (doc.py <prj> style báo FILM_DIRECTION_INCOMPLETE), viết nó từ kịch bản "
                  "trước voice/timeline (docs/NHAN_KICH_BAN.md), rồi doc.py <prj> style lock --note \"overnight: Claude tự chốt, người dùng xem lại\"; "
                  "ghi vào mục Chờ người dùng để người dùng duyệt."]
    elif film["project"] or stage != "1":
        lines.append("Phong cách phim (Film Direction hoặc preset) và Art Direction: đọc bằng doc.py <prj> style; giữ phong cách tổng thể, chỉ thích nghi theo từng chương trong notes.chapters (nếu có).")
    if stage == "2":
        lines.append("Chặng 2 ưu tiên nguồn NAS trước & tiết kiệm token: dùng `doc.py <prj> lines` thay cho mở `narration.json`, viết `media_spec.py`, rồi nếu `film.json` có `nas_folders` thì chạy `doc.py <prj> nas scan`, giao agent Sonnet đọc cặp `nas_mini_NN.tsv` + `nas_mini_NN.jpg` và gộp 1 lệnh `pick lk:<id>=\"mô tả\"[@Place]`, sau đó chạy `doc.py <prj> nas gaps --handover` để xuất `02_B-Roll/MISSING_NAS_BROLL.md`. Vì đây là lượt chạy đêm, sau khi lấy hết clip khớp trên NAS vẫn chạy tiếp 1 lệnh gộp `doc.py <prj> search --all` (tự sinh `mini_N.jpg` 1536px + lưu URL CDN) → agent Sonnet gộp `pick` → `fetch` (0 API call) + `commons` (+ `muse` nếu cần) để lấp tạm phần thiếu cho chuỗi 3a -> 3b không bị dừng.")
    if stage == "3a":
        lines.append("Chặng 3a tự hành (v4.5 — không gọi Antigravity/bridge, không dừng chờ người dùng): dùng `doc.py <prj> lines [--words]` + `doc.py <prj> pool` (không mở JSON thô), chạy `fonts sync` + `style lock gfx`, đạo diễn `overlay_spec.py` + `04_Scripts_Code/heroes/Gnn.md`, chạy `overlays`, dùng `gfxpack --workers 4` giao 3–4 subagent (`Agent`, chỉ đọc file `shard_NN_*.md`, 0 Chrome trong subagent) code `src/custom/<GID>_<kind>.jsx` song song, chạy 1 lệnh `checkgfx` + `reviewpack` (+ `runjob --draft` cho cảnh chuyển động nhiều beat), tự mở xem `reviewpack/board_*.jpg` trên B-roll thật để chấm khắt khe 10 mục Design QA, ghi gộp `job ... --design-qa PASS --checks all=pass`, rồi chạy `runjob` (2 worker song song, tái dùng QA của `checkgfx`) xuất đủ toàn bộ `.mov` trước khi báo STAGE_DONE.")
    if stage == "3b":
        lines.append("Chặng 3b tiết kiệm token & tốc độ: dùng `doc.py <prj> lines` + `doc.py <prj> pool` (không mở `narration.json` / `picks.json` / `overlays.json` thô), gộp batch `music make c1 \"p1\" c2 \"p2\"...`, `music lib q1 / q2`, `sfx lib q1 / q2` và `freesound`, rồi xuất timeline mặc định DaVinci Resolve (`doc.py <prj> review`).")
    if film["note"]:
        lines.append(f"Lời dặn của người dùng: {film['note']}")
    lines += ["",
              f"Hết chặng: ghi 05_Renders/HANDOVER.md (≤ 20 dòng, có mục \"## Chờ người dùng\"; để trống nếu không có gì). "
              f"File phải có khi xong: {', '.join(outputs(project, stage))}.",
              "Dòng cuối cùng của câu trả lời phải là đúng một trong hai:",
              "STAGE_DONE",
              "STAGE_BLOCKED: <lý do ngắn>"]
    return "\n".join(lines)


def model_for(film, stage):
    s = str(stage).lower()
    m = film["model"]
    if isinstance(m, dict):
        m = m.get(s) or (m.get(int(s)) if s.isdigit() else None)
    return m or STAGE_MODEL[s]


def claude(film, project, stage, prompt, sid, resume, logfile):
    """one `claude -p` call; returns (exit code, text of the result or of the error)."""
    cmd = [shutil.which("claude"), "-p", prompt, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--allowedTools", *ALLOWED, "--disallowedTools", "AskUserQuestion", "--add-dir", project, DOC_ROOT]
    cmd += ["--resume", sid] if resume else ["--session-id", sid]
    cmd += ["--model", model_for(film, stage)]
    if not film["use_mcp"]:
        cmd += ["--strict-mcp-config"]           # no MCP servers at night (paid vidIQ tools and the like)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", DOCPIPE_OVERNIGHT="1")
    with open(logfile, "w", encoding="utf-8") as out:
        p = subprocess.Popen(cmd, cwd=ENGINE, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env)
        try:
            code = p.wait(timeout=film["timeout"])
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
            p.wait()
            return -1, f"quá {film['timeout'] / 3600:.1f} giờ, đã dừng session"
        except KeyboardInterrupt:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
            raise
    raw = open(logfile, encoding="utf-8", errors="replace").read()
    dec = json.JSONDecoder()
    for m in reversed(list(re.finditer(r"\{", raw))):
        try:
            j, _ = dec.raw_decode(raw[m.start():])
            if isinstance(j, dict) and any(k in j for k in ("result", "error", "subtype", "is_error")):
                text = str(j.get("result") or j.get("error") or j.get("subtype") or "")
                if j.get("is_error") and not text:
                    text = "error " + str(j.get("subtype"))
                return code, text
        except ValueError:
            continue
    return code, raw[-2000:]


def run_stage(film, project, stage, st, queue_dir):
    """drive one stage to an end: 'done', 'blocked' or 'failed', with a note."""
    rec = st.setdefault("stages", {}).setdefault(str(stage), {})
    rec.setdefault("start", time.time())
    rec.setdefault("sid", str(uuid.uuid4()))
    resume, waited, retries, nudged = bool(rec.get("tries")), 0.0, 0, False
    prompt = brief(film, project, stage)
    while True:
        rec["tries"] = rec.get("tries", 0) + 1
        save_state(queue_dir)
        logfile = os.path.join(queue_dir, "logs", f"{os.path.basename(project)[:30]}_s{stage}_{rec['tries']}.json")
        log(f"  chặng {stage}: session {rec['sid'][:8]} ({'tiếp tục' if resume else 'mới'}), log {os.path.basename(logfile)}")
        code, text = claude(film, project, stage, prompt, rec["sid"], resume, logfile)
        last = marker(text)
        if AUTH.search(text) and not last.startswith("STAGE_"):
            raise Abort("Claude CLI chưa đăng nhập hoặc phiên đăng nhập hết hạn: mở PowerShell, chạy  claude auth login  một lần")
        if resume and re.search(r"no conversation found", text, re.I):       # the session never started: start it afresh
            rec["sid"], resume = str(uuid.uuid4()), False
            continue
        if last.startswith("STAGE_BLOCKED"):
            return "blocked", last.partition(":")[2].strip() or "không ghi lý do"
        missing = fresh_outputs(project, stage, rec["start"])
        if last == "STAGE_DONE":
            return ("done", "") if not missing else ("blocked", "báo xong nhưng thiếu " + ", ".join(missing))
        if not missing and code == 0:
            return "done", "đủ file đầu ra (không có dòng STAGE_DONE)"
        if LIMIT.search(text):
            w = min(limit_wait(text), MAX_WAIT_H * 3600 - waited)
            if w <= 0:
                return "failed", f"chờ hạn mức quá {MAX_WAIT_H} giờ"
            log(f"  hết hạn mức, chờ đến {stamp(now() + datetime.timedelta(seconds=w))}")
            time.sleep(w); waited += w
        elif TRANSIENT.search(text) and retries < 3:
            retries += 1
            log(f"  lỗi tạm ({text[:80]!r}), thử lại sau 5 phút")
            time.sleep(300)
        elif code == -1:
            return "failed", text
        elif not nudged:
            nudged = True
            log(f"  session kết thúc mà chặng chưa xong ({text[-120:]!r}), nhắc làm tiếp một lần")
        else:
            return "failed", (text.strip()[-300:] or f"exit {code}")
        prompt = (f"Tiếp tục CHẶNG {stage} từ chỗ đã dừng, cùng các luật như trên (không hỏi người dùng). "
                  "Dòng cuối cùng: STAGE_DONE hoặc STAGE_BLOCKED: <lý do>.")
        resume = True


# ---------------------------------------------------------------- state and report

STATE = {}


def save_state(queue_dir):
    save_json(os.path.join(queue_dir, "state.json"), STATE)


def report(queue_dir, flist, started):
    stop = STATE.get("_run", {}).get("stopped")
    L = [f"# Chạy đêm — {stamp(started)} → {stamp()}", ""] + ([f"**Dừng giữa chừng:** {stop}", ""] if stop else []) + [
         "| # | Phim | Chặng | Kết quả | Ghi chú |", "|---|---|---|---|---|"]
    waits = []
    for f in flist:
        st = STATE.get(f["key"], {})
        name = os.path.basename(st.get("project") or "") or f["title"] or f["key"]
        for s in f["stages"]:
            r = st.get("stages", {}).get(str(s), {})
            res = {"done": "xong", "blocked": "dừng, cần bạn xem", "failed": "lỗi"}.get(r.get("result"), "chưa chạy")
            took = f" ({(r['end'] - r['start']) / 60:.0f} phút)" if r.get("end") and r.get("start") else ""
            L.append(f"| {f['n']} | {name} | {s}. {STAGES.get(s, '?')} | {res}{took} | {r.get('note', '') or st.get('note', '')} |")
        w = waiting_items(st.get("project"))
        if w:
            waits += [f"## {name}", w, ""]
    L += ["", "# Chờ người dùng", ""] + (waits or ["(không có)"])
    L += ["", "Log từng session: thư mục `logs/` cạnh file này. Chạy lại `python tools/overnight.py` sẽ bỏ qua chặng đã xong."]
    open(os.path.join(queue_dir, "overnight_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


# ---------------------------------------------------------------- main

def film_card(film):
    """the phiếu phim for a queued film: the engine's guess for the script, overridden by what the queue entry says."""
    from docpipe import intake as I
    c, a, sug = I.card(film["script"])
    lang = film["language"] or c["language"]
    if lang != c["language"] and not film["voice"]:
        sug = I.suggestions(lang)
    voice = dict(c["voice"] or {}) if lang == c["language"] else (dict(id=sug[0]["id"], speed=sug[0]["speed"], name=sug[0]["name"]) if sug else {})
    if film["voice"]:
        voice = dict(id=film["voice"], speed=voice.get("speed") if voice.get("id") == film["voice"] else None, name="")
    if film["speed"]:
        voice["speed"] = film["speed"]
    voice.setdefault("speed", 0.9 if lang == "vi" else 0.95)
    voice["speed"] = voice["speed"] or (0.9 if lang == "vi" else 0.95)
    title = film["title"] or c["title"]
    c.update(language=lang, voice=voice or None, title=title, paid_stock=film["paid_stock"],
             note=film["note"], narration=film["narration"], run="overnight", confirmed=True,
             folder=film["folder"] or (I.folder_name(title, a.get("minutes")) if film["title"] else c["folder"]))
    if film["style"]:                                  # the user asked for a preset (queue entry or card "style")
        c["film_direction"] = film["style"]
    elif isinstance(film.get("film_direction"), (dict, str)) and film.get("film_direction"):
        c["film_direction"] = film["film_direction"]     # the Film Direction Claude wrote in the queued card
    if film["music_budget"]:
        c["music_budget"] = film["music_budget"]
    if film["gfx_styles"]:
        c["gfx_styles"] = film["gfx_styles"]
    if film.get("art_direction"):                      # the art direction Claude wrote in the queued card (docs/NHAN_KICH_BAN.md)
        c["art_direction"] = film["art_direction"]
    if film.get("nas_folders"):
        c["nas_folders"] = film["nas_folders"]
    if film["visual_notes"] is not None:
        c["visual_notes"] = bool(film["visual_notes"])
    return c


def create_project(film, queue_dir):
    c = film_card(film)
    if not (c.get("voice") or {}).get("id"):
        return None, f"không chọn được giọng cho ngôn ngữ {c['language']}: ghi voice (id AI33) vào hàng đợi"
    os.makedirs(os.path.join(queue_dir, "phieu"), exist_ok=True)
    cp = os.path.join(queue_dir, "phieu", f"{film['n']:02d}_{slug(c['title'])}.json")
    save_json(cp, c)
    cmd = [sys.executable, os.path.join(ENGINE, "doc.py"), "new", "--intake", cp]
    r = subprocess.run(cmd, cwd=ENGINE, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if r.returncode:
        return None, (r.stdout + r.stderr).strip()[-300:]
    return os.path.join(PROJECTS, c["folder"]), ""


def lock(queue_dir):
    p = os.path.join(queue_dir, ".running")
    if os.path.exists(p):
        pid = open(p, encoding="utf-8").read().strip()
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout if pid.isdigit() else ""
        alive = bool(pid and f',"{pid}",' in out)
        if alive:
            sys.exit(f"overnight đang chạy (PID {pid}); xóa {p} nếu chắc là không")
    open(p, "w", encoding="utf-8").write(str(os.getpid()))
    return p


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    qpath = args[0] if args else os.path.join(QUEUE_DIR, "queue.json")
    queue_dir = os.path.dirname(os.path.abspath(qpath))
    if not os.path.exists(qpath):
        os.makedirs(queue_dir, exist_ok=True)
        save_json(qpath, TEMPLATE)
        sys.exit(f"chưa có hàng đợi: đã tạo mẫu {qpath}\nđiền phim vào rồi chạy lại.")
    try:
        flist = films(load_json(qpath, {}))
    except json.JSONDecodeError as e:
        sys.exit(f"{qpath} dòng {e.lineno}: JSON sai ({e.msg}). Đường dẫn Windows ghi \\\\ hoặc / (D:\\\\4. bot\\\\... hay D:/4. bot/...).")
    if not flist:
        sys.exit(f"{qpath}: films trống")
    STATE.update(load_json(os.path.join(queue_dir, "state.json"), {}))

    log(f"hàng đợi {qpath}: {len(flist)} phim")
    for f in flist:
        st = STATE.get(f["key"], {})
        done = [s for s in f["stages"] if st.get("stages", {}).get(str(s), {}).get("result") == "done"]
        todo = [s for s in f["stages"] if s not in done]
        probs = check(f) if todo else []
        if f["project"]:
            what = f["project"]
        elif todo and not probs:
            c = film_card(f)
            f.update(language=c["language"], title=c["title"])
            what = (f"mới: {c['folder']} ← {os.path.basename(f['script'])} | giọng "
                    f"{(c.get('voice') or {}).get('id') or 'CHƯA CÓ'} ({(c.get('voice') or {}).get('speed')})")
        else:
            what = f"mới: {f['title'] or '?'} ← {os.path.basename(f['script'])}"
        log(f"  {f['n']}. {what} | {('preset ' + f['style']) if f['style'] else 'Film Direction'}, {f['language'] or '?'}, stock trả phí {'có' if f['paid_stock'] else 'không'}"
            f" | chặng cần chạy {todo or 'không (đã xong)'}"
            + (f" ({', '.join(f'{s}: {model_for(f, s)}' for s in todo)})" if todo else "") + ("".join(f"\n       ! {p}" for p in probs)))
    signed_in = logged_in()
    if not signed_in:
        log("! Claude CLI chưa đăng nhập: mở PowerShell, chạy  claude auth login  một lần (dùng tài khoản Claude của bạn)")
    if dry:
        if flist:
            f = flist[0]
            demo = find_project(f["project"]) if f["project"] else os.path.join(PROJECTS, f["folder"] or f"{next_number()}. ...")
            print("\n--- brief chặng", f["stages"][0], "của phim 1 ---\n" + brief(f, demo or "?", f["stages"][0]))
        return

    if not signed_in:
        sys.exit(1)
    os.makedirs(os.path.join(queue_dir, "logs"), exist_ok=True)
    lk = lock(queue_dir)
    started = now()
    STATE.pop("_run", None)
    keep_awake(True)
    try:
        for f in flist:
            st = STATE.setdefault(f["key"], {})
            todo = [s for s in f["stages"] if st.get("stages", {}).get(str(s), {}).get("result") != "done"]
            if not todo:
                continue
            probs = check(f)
            if probs:
                st["note"] = "; ".join(probs)
                log(f"bỏ qua phim {f['n']}: {st['note']}")
                report(queue_dir, flist, started); save_state(queue_dir)
                continue
            project = st.get("project") or (find_project(f["project"]) if f["project"] else None)
            if not project:
                log(f"phim {f['n']}: tạo dự án")
                project, err = create_project(f, queue_dir)
                if not project:
                    st["note"] = "doc.py new lỗi: " + err
                    log(f"  {st['note']}")
                    report(queue_dir, flist, started); save_state(queue_dir)
                    continue
            st["project"] = project
            save_state(queue_dir)
            log(f"phim {f['n']}: {os.path.basename(project)}")
            for s in todo:
                result, note = run_stage(f, project, s, st, queue_dir)
                rec = st["stages"][str(s)]
                rec.update(result=result, note=note, end=time.time())
                save_state(queue_dir); report(queue_dir, flist, started)
                log(f"  chặng {s}: {result}{' — ' + note if note else ''}")
                if result != "done":
                    break                          # later stages need this one; go to the next film
        log("hết hàng đợi")
    except KeyboardInterrupt:
        log("dừng theo Ctrl+C; chạy lại sẽ tiếp từ chặng đang dở")
    except Abort as e:
        log(f"dừng cả lượt: {e}")
        STATE.setdefault("_run", {})["stopped"] = str(e)
    finally:
        keep_awake(False)
        save_state(queue_dir); report(queue_dir, flist, started)
        os.remove(lk)
        log(f"báo cáo: {os.path.join(queue_dir, 'overnight_report.md')}")


if __name__ == "__main__":
    main()
