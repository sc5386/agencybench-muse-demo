#!/usr/bin/env python3
"""
full_bench.py — run Muse Wonder across the ENTIRE AgencyBench-v2 suite.

Reads the real benchmark scenarios (description.json: Query / Deliverables /
Rubric per subtask) from a local AgencyBench clone and, for each scenario:

  1. runs the subtasks sequentially in an isolated workspace (agent loop
     with file / shell / fetch tools, mirroring the paper's scaffold);
  2. scores each subtask attempt with an LLM judge against the rubric
     text (the paper's text-judge role; visual/Docker-sandbox rubrics are
     judged from the deliverable files and marked as text-judged);
  3. if score < 6/10, feeds the failed rubrics back and retries, up to
     --max-attempts (the paper's user-simulation feedback loop);
  4. writes meta_eval.json per scenario (paper-style), resumable: finished
     scenarios are skipped on re-run.

The model API key comes from the META_API_KEY environment variable ONLY.
It is never written to disk and never logged.

Usage (on the Mac):
  export META_API_KEY=...            # do NOT paste the key into chat
  python3 full_bench.py --bench ~/AgencyBench/AgencyBench-v2 --out results
  python3 full_bench.py --bench ~/AgencyBench/AgencyBench-v2 --only Game/scenario4
  python3 full_bench.py --mock       # pipeline test, $0 spend
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

TOOLS = [
    {"type": "function", "function": {"name": "write_file",
        "description": "Write (overwrite) a file inside the workspace.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "read_file",
        "description": "Read a file inside the workspace.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "list_files",
        "description": "List workspace files.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "run_shell",
        "description": "Run a shell command in the workspace (30s timeout).",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "fetch_url",
        "description": "Fetch a web page as text (for research tasks).",
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "finish_task",
        "description": "Call when this subtask's deliverables are complete.",
        "parameters": {"type": "object", "properties": {
            "summary": {"type": "string"}}, "required": ["summary"]}}},
]

def api_call(base_url, key, model, messages, tools=None, temp=0.7):
    payload = {"model": model, "messages": messages, "temperature": temp}
    if tools:
        payload["tools"] = tools
    body = json.dumps(payload).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                 data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {key}")
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read().decode())

def safe_path(ws: Path, p: str) -> Path:
    out = (ws / p).resolve()
    if not str(out).startswith(str(ws.resolve())):
        raise ValueError("path escapes workspace")
    return out

def exec_tool(ws: Path, name: str, args: dict) -> str:
    # A bad tool call (e.g. a path escaping the workspace) must come back to
    # the model as a tool error it can correct — never crash the whole run.
    try:
        return _exec_tool(ws, name, args)
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"

def _exec_tool(ws: Path, name: str, args: dict) -> str:
    if name == "write_file":
        fp = safe_path(ws, args["path"]); fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(args["content"], encoding="utf-8")
        return f"wrote {args['path']} ({len(args['content'])} chars)"
    if name == "read_file":
        fp = safe_path(ws, args["path"])
        return fp.read_text(encoding="utf-8")[:12000] if fp.exists() else "ERROR: no such file"
    if name == "list_files":
        return "\n".join(str(p.relative_to(ws)) for p in sorted(ws.rglob("*")) if p.is_file()) or "(empty)"
    if name == "run_shell":
        try:
            r = subprocess.run(args["command"], shell=True, cwd=ws,
                               capture_output=True, text=True, timeout=30)
            return (r.stdout + r.stderr)[:6000] or "(no output)"
        except subprocess.TimeoutExpired:
            return "ERROR: timed out (30s)"
    if name == "fetch_url":
        try:
            req = urllib.request.Request(args["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                text = resp.read().decode("utf-8", "ignore")
            text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S)
            text = re.sub(r"<[^>]+>", " ", text)
            return re.sub(r"\s+", " ", text)[:12000]
        except Exception as e:
            return f"ERROR: {e}"
    if name == "finish_task":
        return "FINISHED"
    return f"ERROR: unknown tool {name}"

# ------------------------------------------------------------------ mock mode
def mock_agent_turn(ws: Path, subtask_text: str, turn: int):
    if turn > 0:
        return {"role": "assistant", "content": "done",
                "tool_calls": [{"id": "m2", "type": "function", "function": {
                    "name": "finish_task", "arguments": json.dumps({"summary": "mock"})}}]}
    files = re.findall(r"`([\w./-]+\.\w+)`", subtask_text) or ["deliverable.txt"]
    calls = []
    for i, f in enumerate(dict.fromkeys(files)):
        calls.append({"id": f"m{i}", "type": "function", "function": {
            "name": "write_file", "arguments": json.dumps(
                {"path": f, "content": f"<!-- mock deliverable for {f} -->\n" + "mock content\n" * 40})}})
    return {"role": "assistant", "content": "mock: writing deliverables", "tool_calls": calls}

def mock_judge(ws: Path, subtask_text: str):
    files = re.findall(r"`([\w./-]+\.\w+)`", subtask_text)
    ok = all((ws / f).exists() for f in dict.fromkeys(files)) if files else any(ws.iterdir())
    return (10.0 if ok else 4.0), ([] if ok else ["deliverables missing"])

# ------------------------------------------------------------------ judging
PRICES = {  # Meta Model API list prices, USD per token
    "muse-wonder-1.0": (4.0 / 1e6, 20.0 / 1e6),
    "muse-spark-1.3": (1.25 / 1e6, 4.25 / 1e6),
    "muse-spark-1.3-contributor": (0.10 / 1e6, 0.20 / 1e6),  # Meta may train on prompts/completions
}
IN_PRICE, OUT_PRICE = PRICES["muse-wonder-1.0"]

def cost(usage) -> float:
    return usage.get("prompt", 0) * IN_PRICE + usage.get("completion", 0) * OUT_PRICE

def judge(base_url, key, judge_model, ws: Path, subtask_text: str, mock: bool):
    if mock:
        s, f = mock_judge(ws, subtask_text)
        return s, f, {"prompt": 8000, "completion": 200}
    bundle = []
    for p in sorted(ws.rglob("*")):
        if p.is_file() and p.stat().st_size < 200_000:
            try:
                bundle.append(f"=== {p.relative_to(ws)} ===\n" + p.read_text(encoding='utf-8', errors='ignore')[:15000])
            except Exception:
                pass
    prompt = (
        "You are the text judge for an AgencyBench subtask. Score the deliverables "
        "against the rubric, 0-10 (pass threshold 6). Rubrics that require pixel-level "
        "visual measurement should be judged from the code as best as possible and "
        "noted as text-judged.\n\nSUBTASK:\n" + subtask_text[:6000] +
        "\n\nDELIVERABLE FILES:\n" + ("\n".join(bundle)[:40000] or "(none)") +
        '\n\nReply with ONLY JSON: {"score": <0-10>, "failed": ["<failed rubric, short>", ...]}')
    data = api_call(base_url, key, judge_model,
                    [{"role": "user", "content": prompt}], tools=None, temp=0.0)
    u = data.get("usage") or {}
    usage = {"prompt": u.get("prompt_tokens", 0), "completion": u.get("completion_tokens", 0)}
    text = data["choices"][0]["message"].get("content") or "{}"
    m = re.search(r"\{.*\}", text, re.S)
    try:
        j = json.loads(m.group(0)) if m else {}
        return float(j.get("score", 0)), list(j.get("failed", [])), usage
    except Exception:
        return 0.0, ["judge output unparseable"], usage

# ------------------------------------------------------------------ agent loop
def run_subtask(cfg, ws: Path, subtask_text: str, feedback: list[str] | None):
    user = subtask_text
    if feedback:
        user += "\n\nFeedback from evaluation — fix these failed rubrics:\n- " + "\n- ".join(feedback)
    messages = [
        {"role": "system", "content": "You are an autonomous agent in an isolated workspace, evaluated by AgencyBench rubrics. Produce exactly the requested deliverables with the tools, verify them (list/read/shell) before finishing, then call finish_task."},
        {"role": "user", "content": user}]
    usage = {"prompt": 0, "completion": 0, "turns": 0}
    for turn in range(cfg["max_turns"]):
        if cfg["mock"]:
            msg = mock_agent_turn(ws, subtask_text, turn)
            usage["prompt"] += 50000; usage["completion"] += 5000  # synthetic, exercises the budget guard
        else:
            data = api_call(cfg["base_url"], cfg["key"], cfg["model"], messages, tools=TOOLS)
            msg = data["choices"][0]["message"]
            u = data.get("usage") or {}
            usage["prompt"] += u.get("prompt_tokens", 0)
            usage["completion"] += u.get("completion_tokens", 0)
        usage["turns"] += 1
        if cfg.get("budget_usd") and cost(usage) + cfg.get("spent_before", 0.0) >= cfg["budget_usd"]:
            break  # hard cap: stop mid-subtask rather than overshoot
        messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls")})
        calls = msg.get("tool_calls") or []
        if not calls:
            break
        done = False
        for tc in calls:
            fn = tc["function"]["name"]
            try:
                args = json.loads(tc["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            out = exec_tool(ws, fn, args) if fn != "finish_task" else "FINISHED"
            messages.append({"role": "tool", "tool_call_id": tc.get("id", "x"), "content": out})
            if fn == "finish_task":
                done = True
        if done:
            break
    return usage

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default=str(Path.home() / "AgencyBench" / "AgencyBench-v2"))
    ap.add_argument("--out", default="results")
    ap.add_argument("--only", default="", help="e.g. Game/scenario4 (substring match ok)")
    ap.add_argument("--model", default="muse-wonder-1.0")
    ap.add_argument("--judge-model", default="", help="default: same as --model")
    ap.add_argument("--base-url", default="https://api.meta.ai/v1")
    ap.add_argument("--max-turns", type=int, default=60)
    ap.add_argument("--max-attempts", type=int, default=2)
    ap.add_argument("--budget-usd", type=float, default=0.0,
                    help="hard spend cap in USD (agent + judge tokens, at Wonder list prices); 0 = no cap")
    ap.add_argument("--first-only", action="store_true",
                    help="breadth mode: subtask 1 only, for every scenario")
    ap.add_argument("--mock", action="store_true")
    cfg = vars(ap.parse_args())
    if not cfg["judge_model"]:
        cfg["judge_model"] = cfg["model"]
    if cfg["model"] in PRICES:
        global IN_PRICE, OUT_PRICE
        IN_PRICE, OUT_PRICE = PRICES[cfg["model"]]
    cfg["key"] = os.environ.get("META_API_KEY", "") or os.environ.get("MODEL_API_KEY", "")
    if not cfg["mock"] and not cfg["key"]:
        sys.exit("META_API_KEY not set. On the Mac: export META_API_KEY=<your key> "
                 "(from dev.meta.ai) in the same terminal — never paste it into chat.")
    bench, out_root = Path(cfg["bench"]), Path(cfg["out"])
    scenarios = sorted(bench.glob("*/*/description.json"))
    if cfg["only"]:
        scenarios = [s for s in scenarios if cfg["only"] in str(s)]
    print(f"{len(scenarios)} scenarios queued (mock={cfg['mock']}, model={cfg['model']})")
    grand = {"prompt": 0, "completion": 0}
    for desc_path in scenarios:
        rel = desc_path.parent.relative_to(bench)
        out_dir = out_root / rel
        meta_path = out_dir / "meta_eval.json"
        if meta_path.exists():
            prev = json.loads(meta_path.read_text(encoding="utf-8"))
            if not prev.get("partial_budget_stop"):
                print(f"SKIP {rel} (already done)"); continue
            print(f"REDO {rel} (previous run was budget-stopped partway)")
        desc = json.loads(desc_path.read_text(encoding="utf-8"))
        count = int(desc.get("subtask_count", 0))
        if cfg["first_only"]:
            count = min(count, 1)
        ws = out_dir / "workspace"; ws.mkdir(parents=True, exist_ok=True)
        tpl = desc_path.parent / "workspace"
        if tpl.is_dir():
            shutil.copytree(tpl, ws, dirs_exist_ok=True)
        print(f"\n=== {rel}: {count} subtasks ===", flush=True)
        sub_results, feedback = [], None
        t0 = time.time()
        budget_stopped = False
        for i in range(1, count + 1):
            text = desc.get(f"subtask{i}", "")
            attempts, score, failed = 0, 0.0, []
            while attempts < cfg["max_attempts"]:
                if cfg["budget_usd"] and cost(grand) >= cfg["budget_usd"]:
                    print(f"  BUDGET STOP: spent ${cost(grand):.2f} >= cap ${cfg['budget_usd']:.2f}", flush=True)
                    budget_stopped = True
                    break
                attempts += 1
                cfg["spent_before"] = cost(grand)
                usage = run_subtask(cfg, ws, text, feedback if attempts > 1 else None)
                grand["prompt"] += usage["prompt"]; grand["completion"] += usage["completion"]
                score, failed, jusage = judge(cfg["base_url"], cfg["key"], cfg["judge_model"], ws, text, cfg["mock"])
                grand["prompt"] += jusage["prompt"]; grand["completion"] += jusage["completion"]
                print(f"  subtask{i} attempt{attempts}: score={score} turns={usage['turns']} "
                      f"spent=${cost(grand):.2f} failed={failed[:3]}", flush=True)
                if score >= 6.0:
                    break
                feedback = failed or ["score below threshold; improve deliverables against the rubric"]
            if attempts:
                sub_results.append({"subtask": i, "score": score, "attempts": attempts, "failed": failed})
            if budget_stopped:
                break
        s_avg = round(100 * sum(s["score"] for s in sub_results) / (10 * len(sub_results)), 1) if sub_results else 0.0
        meta = {"scenario": str(rel), "model": cfg["model"], "judge_model": cfg["judge_model"],
                "judge_mode": "mock" if cfg["mock"] else "llm-text-judge (visual rubrics text-judged)",
                "S_Avg_percent": s_avg,
                "Att": round(sum(s["attempts"] for s in sub_results) / len(sub_results), 2) if sub_results else 0,
                "seconds": round(time.time() - t0, 1), "subtasks": sub_results,
                "partial_budget_stop": budget_stopped, "spent_usd_running": round(cost(grand), 2)}
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"  -> S_Avg={s_avg}%  Att={meta['Att']}  ({meta['seconds']}s)  running tokens: "
              f"in={grand['prompt']} out={grand['completion']}  spent=${cost(grand):.2f}", flush=True)
        if budget_stopped:
            print(f"\nBUDGET CAP REACHED — stopping the whole run. Total spent ${cost(grand):.2f}. "
                  f"Partial results are saved and resumable.")
            return
    print(f"\nDONE. Total model tokens: in={grand['prompt']} out={grand['completion']}")

if __name__ == "__main__":
    main()
