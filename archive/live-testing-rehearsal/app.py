#!/usr/bin/env python3
"""
AgencyBench Live Demo — mini-app prototype.

Runs a small AgencyBench-style harness (workspace + tools + rubric eval)
against any OpenAI-compatible model endpoint. Default target is the
Meta Model API (Muse Wonder):

    base_url = https://api.meta.ai/v1
    model    = muse-wonder-1.0

The API key is held only in memory for the duration of a run.
It is never written to disk and never logged.

Stdlib only. Run:  python app.py   then open http://localhost:8770
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
RUNS.mkdir(exist_ok=True)
PORT = int(os.environ.get("DEMO_PORT", "8770"))

# ---------------------------------------------------------------- scenarios
# Adapted (Task 1 only) from AgencyBench-v2 Game scenarios, so a live demo
# finishes in minutes instead of the full scenario's ~1M tokens / hours.
SCENARIOS = {
    "tictactoe": {
        "label": "AgencyBench Game scenario4 · Tic-Tac-Toe · Task 1",
        "query": (
            "Create a browser Tic-Tac-Toe game as a single index.html file. "
            "Requirements: a 3x3 board of clickable cells; X moves first and "
            "players alternate; a status line showing whose turn it is or the "
            "result; win detection for all rows, columns and diagonals with "
            "the winning line announced; draw detection when the board is "
            "full; a reset button; expose window.app with a board state "
            "getter (getBoard()) and a reset() method for automated testing. "
            "The board must be centered on the page."
        ),
        "deliverable": "index.html",
    },
    "gomoku": {
        "label": "AgencyBench Game scenario1 · Gomoku · Task 1",
        "query": (
            "Create a static Gomoku launch view as a single index.html file. "
            "Requirements: a centered 15x15 board labeled A-O across and "
            "1-15 down; clicking an intersection places alternating black / "
            "white stones (black first); a Start button; a status bar and a "
            "stone legend; expose window.app with initializeBoard() called "
            "on load. Board width about 640px."
        ),
        "deliverable": "index.html",
    },
}

TOOLS = [
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Write (overwrite) a file inside the run workspace.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read a file inside the run workspace.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "list_files",
        "description": "List files in the run workspace.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a short shell command inside the run workspace (10s timeout).",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "finish_task",
        "description": "Call when the deliverable is complete.",
        "parameters": {"type": "object", "properties": {
            "summary": {"type": "string"}}, "required": ["summary"]}}},
]

# ---------------------------------------------------------------- run state
class Run:
    def __init__(self, rid, cfg):
        self.id, self.cfg = rid, cfg
        self.events = []          # list[dict]
        self.lock = threading.Lock()
        self.done = False
        self.result = None
        self.ws = RUNS / rid
        self.ws.mkdir(parents=True, exist_ok=True)

    def emit(self, kind, text, **kw):
        with self.lock:
            self.events.append({"t": round(time.time() % 100000, 2),
                                "kind": kind, "text": text, **kw})

RUNS_BY_ID: dict[str, Run] = {}

# ---------------------------------------------------------------- tools impl
def safe_path(ws: Path, p: str) -> Path:
    out = (ws / p).resolve()
    if not str(out).startswith(str(ws.resolve())):
        raise ValueError("path escapes workspace")
    return out

def exec_tool(run: Run, name: str, args: dict) -> str:
    ws = run.ws
    if name == "write_file":
        fp = safe_path(ws, args["path"])
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(args["content"], encoding="utf-8")
        return f"wrote {args['path']} ({len(args['content'])} chars)"
    if name == "read_file":
        fp = safe_path(ws, args["path"])
        return fp.read_text(encoding="utf-8")[:8000] if fp.exists() else "ERROR: no such file"
    if name == "list_files":
        return "\n".join(str(p.relative_to(ws)) for p in ws.rglob("*") if p.is_file()) or "(empty)"
    if name == "run_shell":
        try:
            r = subprocess.run(args["command"], shell=True, cwd=ws,
                               capture_output=True, text=True, timeout=10)
            return (r.stdout + r.stderr)[:4000] or "(no output)"
        except subprocess.TimeoutExpired:
            return "ERROR: command timed out (10s)"
    if name == "finish_task":
        return "FINISHED"
    return f"ERROR: unknown tool {name}"

# ---------------------------------------------------------------- model call
def call_model(base_url, api_key, model, messages):
    body = json.dumps({"model": model, "messages": messages,
                       "tools": TOOLS, "temperature": 0.7}).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                 data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {api_key}")
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode())

MOCK_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Tic-Tac-Toe</title>
<style>body{display:flex;flex-direction:column;align-items:center;font-family:sans-serif}
#board{display:grid;grid-template-columns:repeat(3,90px);gap:4px;margin:16px auto}
.cell{width:90px;height:90px;font-size:42px;display:flex;align-items:center;justify-content:center;border:2px solid #333;cursor:pointer;background:#fff}</style></head>
<body><h1>Tic-Tac-Toe</h1><div id="status-bar">X's turn</div><div id="board"></div>
<button id="reset">Reset</button><script>
const LINES=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
let board=Array(9).fill(''),turn='X',over=false;
const boardEl=document.getElementById('board'),statusEl=document.getElementById('status-bar');
function checkWinner(){for(const L of LINES){const[a,b,c]=L;if(board[a]&&board[a]===board[b]&&board[a]===board[c])return board[a];}return board.every(v=>v)?'draw':null;}
function render(){boardEl.innerHTML='';board.forEach((v,i)=>{const d=document.createElement('div');d.className='cell';d.textContent=v;d.onclick=()=>play(i);boardEl.appendChild(d);});}
function play(i){if(over||board[i])return;board[i]=turn;const w=checkWinner();if(w){over=true;statusEl.textContent=w==='draw'?'Draw!':w+' wins!';}else{turn=turn==='X'?'O':'X';statusEl.textContent=turn+"'s turn";}render();}
function reset(){board=Array(9).fill('');turn='X';over=false;statusEl.textContent="X's turn";render();}
document.getElementById('reset').onclick=reset;
window.app={getBoard:()=>board.slice(),reset};render();
</script></body></html>"""

MOCK_GOMOKU_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Gomoku</title>
<style>body{display:flex;flex-direction:column;align-items:center;font-family:sans-serif}
#board{width:640px;height:640px;margin:12px auto;display:grid;grid-template-columns:repeat(15,1fr);grid-template-rows:repeat(15,1fr);background:#dcb35c;border:2px solid #333}
.intersection{display:flex;align-items:center;justify-content:center;cursor:pointer;border:1px solid #a67c2e}
.stone{width:30px;height:30px;border-radius:50%}.black{background:#111}.white{background:#f8f8f8;border:1px solid #999}</style></head>
<body><h1>Gomoku</h1><div id="status-bar">Press Start — black moves first</div>
<div id="legend">Legend: ● black stone &nbsp; ○ white stone · columns A-O, rows 1-15 · 225 intersections</div>
<button id="start">Start</button><div id="board"></div><script>
// 15x15 Gomoku launch view: 225 intersections, labeled A-O across, 1-15 down.
let board=[],turn='black',started=false;
const boardEl=document.getElementById('board'),statusEl=document.getElementById('status-bar');
function initializeBoard(){board=Array(225).fill('');turn='black';boardEl.innerHTML='';
 for(let i=0;i<225;i++){const d=document.createElement('div');d.className='intersection';d.dataset.i=i;
  d.title=String.fromCharCode(65+(i%15))+(Math.floor(i/15)+1);d.onclick=()=>place(i,d);boardEl.appendChild(d);}
 statusEl.textContent='Board ready — black to move';}
function place(i,d){if(!started||board[i])return;board[i]=turn;const s=document.createElement('div');
 s.className='stone '+turn;d.appendChild(s);statusEl.textContent=(turn==='black'?'White':'Black')+' to move';turn=turn==='black'?'white':'black';}
document.getElementById('start').onclick=()=>{started=true;initializeBoard();};
window.app={initializeBoard};initializeBoard();
</script></body></html>"""

def mock_turn(run: Run, turn: int, messages):
    """Offline stand-in model: exercises the full loop with zero API spend."""
    time.sleep(0.6)
    if turn == 0:
        html = MOCK_GOMOKU_HTML if run.cfg["scenario"] == "gomoku" else MOCK_HTML
        return {"role": "assistant", "content": "Mock model: building the deliverable.",
                "tool_calls": [{"id": "m1", "type": "function", "function": {
                    "name": "write_file", "arguments": json.dumps(
                        {"path": "index.html", "content": html})}}]}
    return {"role": "assistant", "content": "Done.",
            "tool_calls": [{"id": "m2", "type": "function", "function": {
                "name": "finish_task", "arguments": json.dumps(
                    {"summary": "Mock run complete"})}}]}

# ---------------------------------------------------------------- rubric eval
def evaluate(run: Run, scenario_key: str) -> dict:
    """Small rule-based rubric in AgencyBench style (0-10). The real
    benchmark additionally uses Docker-sandbox vision/text judges."""
    fp = run.ws / SCENARIOS[scenario_key]["deliverable"]
    checks = []
    def chk(name, ok): checks.append({"rubric": name, "pass": bool(ok)})
    if not fp.exists():
        return {"score": 0.0, "checks": [{"rubric": "deliverable exists", "pass": False}]}
    html = fp.read_text(encoding="utf-8", errors="ignore")
    low = html.lower()
    chk("deliverable exists and is non-trivial (>500 bytes)", len(html) > 500)
    if scenario_key == "tictactoe":
        chk("3x3 board / 9 cells logic present", ("repeat(3" in low) or low.count("cell") >= 3)
        chk("win detection present", "win" in low and ("checkwinner" in low.replace(" ", "") or "lines" in low or "winner" in low))
        chk("draw / full-board detection", "draw" in low or "every" in low)
        chk("status line present", "status" in low)
        chk("reset control present", "reset" in low)
        chk("window.app test hooks (getBoard/reset)", "window.app" in low and "getboard" in low)
        chk("board centered", "margin" in low and ("auto" in low or "center" in low or "flex" in low))
    else:
        chk("15x15 board (225 intersections)", "15" in low and ("225" in low or "repeat(15" in low or "grid" in low))
        chk("A-O / 1-15 labels", "a" in low and "15" in low)
        chk("alternating stones, black first", "black" in low and "white" in low)
        chk("start button present", "start" in low)
        chk("status bar + legend", "status" in low and "legend" in low)
        chk("window.app initializeBoard on load", "window.app" in low and "initializeboard" in low)
        chk("board centered, ~640px", "640" in low and ("auto" in low or "center" in low or "flex" in low))
    passed = sum(c["pass"] for c in checks)
    score = round(10 * passed / len(checks), 1) if checks else 0.0
    return {"score": score, "checks": checks}

# ---------------------------------------------------------------- agent loop
def run_agent(run: Run):
    cfg = run.cfg
    sc = SCENARIOS[cfg["scenario"]]
    run.emit("info", f"Scenario: {sc['label']}")
    run.emit("info", f"Model: {cfg['model']} @ {cfg['base_url']}  (mock={cfg['mock']})")
    messages = [
        {"role": "system", "content": "You are a helpful assistant working in an isolated workspace. Use the tools to produce exactly the requested deliverable file, then call finish_task."},
        {"role": "user", "content": sc["query"] + f"\nDeliverable: {sc['deliverable']}"},
    ]
    usage = {"calls": 0}
    try:
        for turn in range(cfg["max_turns"]):
            if cfg["mock"]:
                msg = mock_turn(run, turn, messages)
            else:
                data = call_model(cfg["base_url"], cfg["api_key"], cfg["model"], messages)
                msg = data["choices"][0]["message"]
                u = data.get("usage") or {}
                usage["calls"] += 1
                run.emit("usage", f"turn {turn+1}: tokens in={u.get('prompt_tokens','?')} out={u.get('completion_tokens','?')}")
            if msg.get("content"):
                run.emit("model", msg["content"][:600])
            messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls")})
            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                run.emit("info", "Model returned no tool calls; stopping.")
                break
            finished = False
            for tc in tool_calls:
                fn = tc["function"]["name"]
                try:
                    args = json.loads(tc["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                run.emit("tool", f"{fn}({', '.join(args.keys())})")
                out = exec_tool(run, fn, args) if fn != "finish_task" else "FINISHED"
                run.emit("result", out[:300])
                messages.append({"role": "tool", "tool_call_id": tc.get("id", "x"),
                                 "content": out})
                if fn == "finish_task":
                    finished = True
            if finished:
                break
    except urllib.error.HTTPError as e:
        run.emit("error", f"Model API HTTP {e.code}: {e.read().decode()[:400]}")
    except Exception as e:  # keep the demo alive; surface the failure honestly
        run.emit("error", f"{type(e).__name__}: {e}")
    result = evaluate(run, cfg["scenario"])
    result.update({"run_id": run.id, "model": cfg["model"], "mock": cfg["mock"]})
    (run.ws / "meta_eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    run.result = result
    run.emit("score", f"Rubric score: {result['score']} / 10 "
                      f"({sum(c['pass'] for c in result['checks'])}/{len(result['checks'])} rubrics passed)")
    run.done = True

# ---------------------------------------------------------------- http layer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            body = (ROOT / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        m = re.match(r"/api/events/([\w-]+)\?since=(\d+)", self.path)
        if m:
            run = RUNS_BY_ID.get(m.group(1))
            if not run: return self._json({"error": "no run"}, 404)
            since = int(m.group(2))
            return self._json({"events": run.events[since:], "done": run.done,
                               "result": run.result})
        m = re.match(r"/api/preview/([\w-]+)/(.+)", self.path)
        if m:
            run = RUNS_BY_ID.get(m.group(1))
            if not run: return self._json({"error": "no run"}, 404)
            fp = safe_path(run.ws, m.group(2))
            if not fp.exists(): return self._json({"error": "not built yet"}, 404)
            body = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/api/scenarios":
            return self._json({k: v["label"] for k, v in SCENARIOS.items()})
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path != "/api/run":
            return self._json({"error": "not found"}, 404)
        n = int(self.headers.get("Content-Length", "0"))
        cfg_in = json.loads(self.rfile.read(n) or b"{}")
        mock = bool(cfg_in.get("mock")) or (cfg_in.get("api_key") == "mock")
        if not mock and not cfg_in.get("api_key"):
            return self._json({"error": "API key required (or tick Mock mode)"}, 400)
        rid = f"run-{int(time.time())}"
        cfg = {"api_key": cfg_in.get("api_key", ""),   # memory only, never persisted
               "base_url": cfg_in.get("base_url") or "https://api.meta.ai/v1",
               "model": cfg_in.get("model") or "muse-wonder-1.0",
               "scenario": cfg_in.get("scenario") if cfg_in.get("scenario") in SCENARIOS else "tictactoe",
               "max_turns": max(1, min(60, int(cfg_in.get("max_turns") or 25))),
               "mock": mock}
        run = Run(rid, cfg)
        RUNS_BY_ID[rid] = run
        threading.Thread(target=run_agent, args=(run,), daemon=True).start()
        self._json({"run_id": rid})

if __name__ == "__main__":
    print(f"AgencyBench Live Demo on http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
