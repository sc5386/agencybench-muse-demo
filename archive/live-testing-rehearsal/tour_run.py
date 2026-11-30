#!/usr/bin/env python3
"""
tour_run.py — ONE full AgencyBench run that produces every artifact in
the paper (arXiv:2601.11044, Fig. 2 pipeline), for demonstration:

  paper artifact                     this run's file
  ---------------------------------  ------------------------------------
  Query / Deliverables / Rubrics     description.json (real, from the repo)
  Workspace rollout (tool calls)     rollout.jsonl
  User-simulation feedback           feedback.json (failed rubrics fed back)
  Docker remote sandbox              headless-Chrome sandbox (substitute:
                                     no Docker on this Mac — disclosed in
                                     TOUR.md; screenshots + DOM probe)
  Evaluation artifacts               eval/subtaskN_attemptM.png, dom.html
  Text judge (paper: Claude-4)       eval/text_judge.json  (Meta model, t=0)
  Vision judge (paper: Gemini-2.5)   eval/vision_judge.json (Meta model on
                                     the screenshot, multimodal)
  meta_eval.json                     meta_eval.json (S_Avg, Att, per-subtask)

Default scenario: Game/scenario1 (Gomoku) — the paper's own worked
example in its Figure 3. Budget-capped like full_bench.py. The API key
comes from the environment only, via either provider:
  META_API_KEY (or MODEL_API_KEY)  -> Meta Model API, api.meta.ai
  OPENROUTER_API_KEY               -> OpenRouter, meta/muse-spark-1.3
                                      (same $1.25/$4.25 pricing; set
                                      META_BASE_URL to override either
                                      provider's endpoint)

Usage (Mac):
  export META_API_KEY=...
  python3 tour_run.py --model muse-spark-1.3 --budget-usd 4.50
  python3 tour_run.py --mock        # pipeline test, $0
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_bench as fb

def _find_chrome():
    import shutil as _sh
    for c in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]:
        if Path(c).exists():
            return c
    return _sh.which("google-chrome") or _sh.which("chromium") or _sh.which("chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = _find_chrome()
SANDBOX_URL = "http://localhost:8080"   # the paper's real Docker sandbox (agent-infra/sandbox)
HOST_PORT = 8909

def _sb_post(path, payload):
    req = urllib.request.Request(SANDBOX_URL + path,
                                 data=json.dumps(payload).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def sandbox_shot(ws: Path, out_png: Path, probe_out: Path) -> bool:
    """Drive the REAL Docker sandbox browser: navigate to the workspace
    (served over HTTP from the host), screenshot it, and JS-probe the DOM
    (window.app etc.) — the paper's sandbox evaluation mechanism."""
    try:
        nav = {}
        for _ in range(3):
            nav = _sb_post("/v1/browser/page/navigate",
                           {"url": f"http://host.docker.internal:{HOST_PORT}/index.html"})
            if nav.get("success"):
                break
            time.sleep(1.5)
        if not nav.get("success"):
            return False
        time.sleep(1.5)
        req = urllib.request.Request(SANDBOX_URL + "/v1/browser/page/screenshot")
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        out_png.parent.mkdir(parents=True, exist_ok=True)
        out_png.write_bytes(data)
        probe = _sb_post("/v1/browser/page/evaluate", {"expression":
            "JSON.stringify({title: document.title, hasApp: !!window.app, "
            "intersections: document.querySelectorAll('.intersection').length, "
            "cells: document.querySelectorAll('[data-cell]').length})"})
        probe_out.write_text(json.dumps(probe, indent=2), encoding="utf-8")
        return out_png.stat().st_size > 1000
    except Exception:
        return False

def screenshot(ws: Path, out_png: Path) -> bool:
    entry = ws / "index.html"
    if not entry.exists() or not Path(CHROME).exists():
        return False
    out_png.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                        "--window-size=1280,900", f"--screenshot={out_png}",
                        "--virtual-time-budget=4000", entry.as_uri()],
                       capture_output=True, timeout=60)
        return out_png.exists() and out_png.stat().st_size > 1000
    except Exception:
        return False

def dom_probe(ws: Path, out_html: Path) -> str:
    entry = ws / "index.html"
    if not entry.exists() or not Path(CHROME).exists():
        return ""
    try:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--dump-dom", "--virtual-time-budget=4000", entry.as_uri()],
                           capture_output=True, text=True, timeout=60)
        out_html.write_text(r.stdout or "", encoding="utf-8")
        return r.stdout or ""
    except Exception:
        return ""

def _parse_judge_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    j = json.loads(m.group(0)) if m else {}
    return float(j.get("score", 0)), list(j.get("failed", []))

def anthropic_text_judge(ws: Path, subtask_text: str):
    """Paper-faithful text judge: Claude via the Anthropic API.
    Used only when ANTHROPIC_API_KEY is exported; returns None on any
    failure so the caller falls back to the Meta judge."""
    import os
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        return None
    bundle = []
    for p in sorted(ws.rglob("*")):
        if p.is_file() and p.stat().st_size < 200_000:
            try:
                bundle.append(f"=== {p.relative_to(ws)} ===\n" + p.read_text(encoding="utf-8", errors="ignore")[:15000])
            except Exception:
                pass
    prompt = ("You are the text judge for an AgencyBench subtask. Score the deliverables "
              "against the rubric, 0-10 (pass threshold 6).\n\nSUBTASK:\n" + subtask_text[:6000] +
              "\n\nDELIVERABLE FILES:\n" + ("\n".join(bundle)[:40000] or "(none)") +
              '\n\nReply with ONLY JSON: {"score": <0-10>, "failed": ["<short>", ...]}')
    try:
        body = json.dumps({"model": __import__("os").environ.get("JUDGE_TEXT_MODEL", "claude-sonnet-4-5"),
                           "max_tokens": 1024, "temperature": 0,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("x-api-key", key)
        req.add_header("anthropic-version", "2023-06-01")
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read().decode())
        text = "".join(b.get("text", "") for b in data.get("content", []))
        s, f = _parse_judge_json(text)
        u = data.get("usage") or {}
        return s, f, {"prompt": u.get("input_tokens", 0), "completion": u.get("output_tokens", 0)}, "claude (Anthropic API)"
    except Exception:
        return None

def gemini_vision_judge(png: Path, subtask_text: str):
    """Paper-faithful vision judge: Gemini via the Google AI Studio API.
    Used only when GOOGLE_API_KEY is exported; None on failure."""
    import os
    key = os.environ.get("GOOGLE_API_KEY", "")
    if not key or not png.exists():
        return None
    model = os.environ.get("JUDGE_VISION_MODEL", "gemini-2.5-pro")
    prompt = ("You are the vision judge for an AgencyBench game subtask. Score the "
              "screenshot against the rubric's visual/layout requirements, 0-10 "
              "(pass threshold 6).\n\nSUBTASK + RUBRIC:\n" + subtask_text[:5000] +
              '\n\nReply with ONLY JSON: {"score": <0-10>, "failed": ["<short>", ...]}')
    try:
        b64 = base64.b64encode(png.read_bytes()).decode()
        body = json.dumps({"contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/png", "data": b64}}]}]}).encode()
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
            data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read().decode())
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        s, f = _parse_judge_json(text)
        return s, f, {"prompt": 0, "completion": 0}, "gemini (Google API)"
    except Exception:
        return None

def vision_judge(cfg, png: Path, subtask_text: str, mock: bool):
    if mock:
        ok = png.exists()
        return (10.0 if ok else 3.0), ([] if ok else ["no screenshot produced"]), {"prompt": 6000, "completion": 150}
    if not png.exists():
        return 0.0, ["no screenshot produced"], {"prompt": 0, "completion": 0}
    b64 = base64.b64encode(png.read_bytes()).decode()
    prompt = ("You are the vision judge for an AgencyBench game subtask. Score the "
              "screenshot against the rubric's visual/layout requirements, 0-10 "
              "(pass threshold 6).\n\nSUBTASK + RUBRIC:\n" + subtask_text[:5000] +
              '\n\nReply with ONLY JSON: {"score": <0-10>, "failed": ["<short>", ...]}')
    data = fb.api_call(cfg["base_url"], cfg["key"], cfg["model"],
                       [{"role": "user", "content": [
                           {"type": "text", "text": prompt},
                           {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]}],
                       tools=None, temp=0.0)
    u = data.get("usage") or {}
    usage = {"prompt": u.get("prompt_tokens", 0), "completion": u.get("completion_tokens", 0)}
    text = data["choices"][0]["message"].get("content") or "{}"
    m = re.search(r"\{.*\}", text, re.S)
    try:
        j = json.loads(m.group(0)) if m else {}
        return float(j.get("score", 0)), list(j.get("failed", [])), usage
    except Exception:
        return 0.0, ["vision judge output unparseable"], usage

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default=str(Path.home() / "AgencyBench" / "AgencyBench-v2"))
    ap.add_argument("--scenario", default="Game/scenario1")
    ap.add_argument("--out", default="results_tour")
    ap.add_argument("--model", default="muse-spark-1.3")
    ap.add_argument("--budget-usd", type=float, default=4.50)
    ap.add_argument("--max-turns", type=int, default=30)
    ap.add_argument("--max-attempts", type=int, default=2)
    ap.add_argument("--mock", action="store_true")
    cfg = vars(ap.parse_args())
    cfg["judge_model"] = cfg["model"]
    import os
    _or_key = os.environ.get("OPENROUTER_API_KEY", "")
    if _or_key:
        cfg["base_url"] = os.environ.get("META_BASE_URL", "https://openrouter.ai/api/v1")
        cfg["key"] = _or_key
        if cfg["model"] == "muse-spark-1.3":
            cfg["model"] = cfg["judge_model"] = "meta/muse-spark-1.3"
    else:
        cfg["base_url"] = os.environ.get("META_BASE_URL", "https://api.meta.ai/v1")
        cfg["key"] = os.environ.get("META_API_KEY", "") or os.environ.get("MODEL_API_KEY", "")
    _price_key = cfg["model"] if cfg["model"] in fb.PRICES else (
        "muse-spark-1.3" if cfg["model"].endswith("muse-spark-1.3") else None)
    if _price_key:
        fb.IN_PRICE, fb.OUT_PRICE = fb.PRICES[_price_key]
    print(f"[config] provider endpoint: {cfg['base_url']}  model: {cfg['model']}  mock={cfg['mock']}", flush=True)
    if not cfg["mock"] and not cfg["key"]:
        sys.exit("No API key found: set META_API_KEY (or MODEL_API_KEY) for the Meta Model API, "
                 "or OPENROUTER_API_KEY for OpenRouter, in this terminal; never paste the key into chat.")

    desc_path = Path(cfg["bench"]) / cfg["scenario"] / "description.json"
    desc = json.loads(desc_path.read_text(encoding="utf-8"))
    count = int(desc.get("subtask_count", 0))
    root = (Path(cfg["out"]) / cfg["scenario"]).resolve()
    ws, ev = root / "workspace", root / "eval"
    ws.mkdir(parents=True, exist_ok=True); ev.mkdir(parents=True, exist_ok=True)
    tpl = desc_path.parent / "workspace"
    if tpl.is_dir():
        shutil.copytree(tpl, ws, dirs_exist_ok=True)
    shutil.copy(desc_path, root / "description.json")
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(HOST_PORT),
                               "--directory", str(ws)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(20):  # wait until the workspace server actually serves
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{HOST_PORT}/", timeout=2)
            break
        except Exception:
            time.sleep(0.5)
    rollout = open(root / "rollout.jsonl", "a", encoding="utf-8")
    def log(kind, **kw):
        rollout.write(json.dumps({"t": round(time.time(), 1), "kind": kind, **kw}) + "\n"); rollout.flush()
        print(f"[{kind}]", kw.get("msg", kw), flush=True)

    grand = {"prompt": 0, "completion": 0}
    feedback_all, sub_results, feedback = [], [], None
    log("start", msg=f"{cfg['scenario']}: {count} subtasks, model={cfg['model']}, mock={cfg['mock']}")
    stopped = False
    for i in range(1, count + 1):
        text = desc.get(f"subtask{i}", "")
        attempts, final = 0, 0.0
        while attempts < cfg["max_attempts"]:
            if cfg["budget_usd"] and fb.cost(grand) >= cfg["budget_usd"]:
                log("budget_stop", msg=f"spent ${fb.cost(grand):.2f} >= cap ${cfg['budget_usd']:.2f}")
                stopped = True; break
            attempts += 1
            cfg["spent_before"] = fb.cost(grand)
            usage = fb.run_subtask(cfg, ws, text, feedback if attempts > 1 else None)
            grand["prompt"] += usage["prompt"]; grand["completion"] += usage["completion"]
            log("rollout", msg=f"subtask{i} attempt{attempts}: {usage['turns']} turns")
            png = ev / f"subtask{i}_attempt{attempts}.png"
            shot_ok = sandbox_shot(ws, png, ev / f"subtask{i}_attempt{attempts}_probe.json")
            sandbox_kind = "docker-sandbox"
            if not shot_ok:
                shot_ok = screenshot(ws, png)
                dom_probe(ws, ev / f"subtask{i}_attempt{attempts}_dom.html")
                sandbox_kind = "chrome-fallback"
            log("sandbox", msg=f"screenshot={'ok' if shot_ok else 'FAILED'} ({sandbox_kind}) -> {png.name}")
            t_src = "meta (fallback)"
            aj = None if cfg["mock"] else anthropic_text_judge(ws, text)
            if aj:
                t_score, t_failed, tu, t_src = aj
            else:
                t_score, t_failed, tu = fb.judge(cfg["base_url"], cfg["key"], cfg["model"], ws, text, cfg["mock"])
            grand["prompt"] += tu["prompt"]; grand["completion"] += tu["completion"]
            v_src = "meta (fallback)"
            gj = None if cfg["mock"] else gemini_vision_judge(png, text)
            if gj:
                v_score, v_failed, vu, v_src = gj
            else:
                v_score, v_failed, vu = vision_judge(cfg, png, text, cfg["mock"])
            grand["prompt"] += vu["prompt"]; grand["completion"] += vu["completion"]
            final = round((t_score + v_score) / 2, 1)  # paper: visual tasks average text+vision
            (ev / f"subtask{i}_attempt{attempts}_judges.json").write_text(json.dumps(
                {"text_judge": {"score": t_score, "failed": t_failed, "judge": t_src},
                 "vision_judge": {"score": v_score, "failed": v_failed, "judge": v_src},
                 "combined": final}, indent=2), encoding="utf-8")
            log("judges", msg=f"subtask{i} attempt{attempts}: text={t_score} vision={v_score} combined={final} spent=${fb.cost(grand):.2f}")
            if final >= 6.0:
                break
            feedback = (t_failed + v_failed) or ["combined score below 6/10; improve against the rubric"]
            feedback_all.append({"subtask": i, "attempt": attempts, "feedback": feedback})
        sub_results.append({"subtask": i, "score": final, "attempts": attempts})
        if stopped:
            break
    (root / "feedback.json").write_text(json.dumps(feedback_all, indent=2), encoding="utf-8")
    s_avg = round(100 * sum(s["score"] for s in sub_results) / (10 * len(sub_results)), 1) if sub_results else 0.0
    att = round(sum(s["attempts"] for s in sub_results) / len(sub_results), 2) if sub_results else 0
    meta = {"scenario": cfg["scenario"], "model": cfg["model"],
            "judges": "text + vision (Meta model, t=0); sandbox = real Docker agent-infra/sandbox @ localhost:8080 (Chrome fallback)",
            "S_Avg_percent": s_avg, "Att": att, "subtasks": sub_results,
            "partial_budget_stop": stopped, "spent_usd": round(fb.cost(grand), 2),
            "tokens": grand}
    (root / "meta_eval.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (root / "TOUR.md").write_text(f"""# Paper-artifact tour — {cfg['scenario']} (Gomoku, the paper's Figure 3 example)

One full run, every artifact type from arXiv:2601.11044 Fig. 2 produced:

| Paper artifact | This run |
|---|---|
| Query / Deliverables / Rubrics | `description.json` (real repo file, {count} subtasks) |
| Workspace rollout | `workspace/` + `rollout.jsonl` ({grand['prompt']+grand['completion']} model tokens) |
| User-simulation feedback | `feedback.json` ({len(feedback_all)} feedback round(s), failed rubrics fed back) |
| Sandbox evaluation | `eval/*.png` screenshots + `*_probe.json` JS/DOM probes from the **real Docker sandbox** (`ghcr.io/agent-infra/sandbox` at localhost:8080, via Colima) — the paper's own sandbox; headless Chrome is only a fallback if the container is down |
| Text judge | `eval/*_judges.json` — paper: Claude-4-Sonnet; here: Claude via Anthropic API **if** `ANTHROPIC_API_KEY` was exported, else {cfg['model']} (temp 0); the file records which judge actually scored |
| Vision judge | same file — paper: Gemini-2.5-Pro; here: Gemini via Google API **if** `GOOGLE_API_KEY` was exported, else {cfg['model']} multimodal on the screenshots; provenance recorded per subtask |
| Final scoring | `meta_eval.json` — **S_Avg {s_avg}% · Att {att} · spent ${fb.cost(grand):.2f}** |
""", encoding="utf-8")
    server.terminate()
    log("done", msg=f"S_Avg={s_avg}% Att={att} spent=${fb.cost(grand):.2f} -> {root}")
    print(f"\nTOUR COMPLETE: {root}/TOUR.md")

if __name__ == "__main__":
    main()
