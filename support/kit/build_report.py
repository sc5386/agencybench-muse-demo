#!/usr/bin/env python3
"""Build a self-contained visual HTML report from an official AgencyBench run.

Usage: python build_report.py <run-folder> [output.html]
The run folder must contain meta_eval.json (the harness output).
Screenshots (winner.png / diagnostics.png) are picked up from the run's
evalspace folders when present. Standing rule (user, 2026-11-27): every
run ends with this report step.
"""
import json, base64, html, re, sys
from pathlib import Path

run_dir = Path(sys.argv[1])
out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else run_dir / "report.html"
d = json.loads((run_dir / "meta_eval.json").read_text())

def find_shot(pattern):
    hits = sorted(run_dir.glob(pattern))
    if not hits:
        return None
    p = hits[-1]
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()

def query_of(prompt):
    m = re.split(r"Query:\s*", prompt, maxsplit=1)
    q = m[1] if len(m) > 1 else prompt
    q = " ".join(q.split())
    return q[:170] + ("…" if len(q) > 170 else "")

def passed(v):
    return v is True or v == "True"

def bar(label, score, ok):
    pct = float(score) * 10
    cls = "pass" if ok else "fail"
    return (f'<div class="bar-row"><span class="bar-label">{label}</span>'
            f'<div class="bar-track"><div class="bar-fill {cls}" style="width:{pct:.0f}%"></div>'
            f'<div class="bar-threshold"></div></div>'
            f'<span class="bar-score {cls}">{float(score):.0f}/10</span></div>')

cards, feedback_rows = [], []
n_pass = 0
n_attempts = 0
for name, sub in d["subtasks"].items():
    n = name.replace("subtask", "")
    atts = sub["attempts"]
    n_attempts += len(atts)
    final = atts[-1]["status"]
    if final == "pass":
        n_pass += 1
    badge = ('<span class="badge pass">PASS</span>' if final == "pass"
             else '<span class="badge fail">FAIL</span>')
    att_html = []
    for att in atts:
        tr, vr = att["text_result"], att["vision_result"]
        att_html.append(
            f'<div class="attempt"><div class="attempt-head">Attempt {att["attempt_index"]} '
            f'<span class="attempt-status {att["status"]}">{"✓ passed" if att["status"] == "pass" else "↻ retry / failed"}</span></div>'
            + bar("Text · Sonnet 4.5", tr["score"], passed(tr["passed"]))
            + bar("Vision · Gemini 2.5 Pro", vr["score"], passed(vr["passed"]))
            + f'<div class="quote"><b>Text judge:</b> {html.escape(tr["reason"])}</div>'
            + f'<div class="quote"><b>Vision judge:</b> {html.escape(vr["reason"])}</div></div>')
    cards.append(f'<section class="card"><div class="card-head"><h3>Subtask {n}</h3>{badge}</div>'
                 f'<p class="query">{html.escape(query_of(atts[0]["prompt"]))}</p>{"".join(att_html)}</section>')
    if len(atts) > 1:
        a1, a2 = atts[0], atts[1]
        dt = float(a2["text_result"]["score"]) - float(a1["text_result"]["score"])
        dv = float(a2["vision_result"]["score"]) - float(a1["vision_result"]["score"])
        feedback_rows.append(
            f'<div class="fb-row"><span>Subtask {n}</span>'
            f'<span>text {float(a1["text_result"]["score"]):.0f} → {float(a2["text_result"]["score"]):.0f} <b>({dt:+.0f})</b></span>'
            f'<span>vision {float(a1["vision_result"]["score"]):.0f} → {float(a2["vision_result"]["score"]):.0f} <b>({dv:+.0f})</b></span></div>')

shots_html = ""
img_w = find_shot("subtask*/evalspace/attempt_*/winner.png")
img_d = find_shot("subtask*/evalspace/attempt_*/diagnostics.png")
if img_w or img_d:
    figs = ""
    if img_w:
        figs += f'<figure><img src="{img_w}"><figcaption>Win-detection banner (eval screenshot)</figcaption></figure>'
    if img_d:
        figs += f'<figure><img src="{img_d}"><figcaption>Final deliverable — diagnostics panel (eval screenshot)</figcaption></figure>'
    shots_html = f'<div class="shots">{figs}</div>'

page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AgencyBench Official Run — Gomoku (Game/scenario1) · Muse Spark 1.3</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f4f5fa; color: #1c2333; padding: 32px 16px 48px; }
.wrap { max-width: 1080px; margin: 0 auto; }
header { background: linear-gradient(135deg, #232946, #353d6e); color: #fff; border-radius: 16px; padding: 28px 32px; }
header h1 { font-size: 28px; margin-bottom: 6px; }
header p.sub { color: #c3c9ec; font-size: 15px; margin-bottom: 16px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22); padding: 5px 11px; border-radius: 999px; font-size: 12.5px; }
.kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 16px 0; }
.kpi { background: #fff; border-radius: 12px; padding: 16px; text-align: center; box-shadow: 0 1px 3px rgba(20,24,60,.08); }
.kpi .num { font-size: 30px; font-weight: 800; color: #232946; }
.kpi .lbl { font-size: 12.5px; color: #667; margin-top: 2px; }
.panel { background: #fff; border-radius: 12px; padding: 20px 22px; margin: 16px 0; box-shadow: 0 1px 3px rgba(20,24,60,.08); }
.panel h2 { font-size: 17px; margin-bottom: 10px; color: #232946; }
.fb-row { display: flex; gap: 26px; padding: 6px 0; border-bottom: 1px dashed #e3e5f0; font-size: 14px; }
.fb-row:last-child { border-bottom: none; }
.fb-row span:first-child { font-weight: 700; min-width: 84px; }
.card { background: #fff; border-radius: 12px; padding: 20px 22px; margin: 14px 0; box-shadow: 0 1px 3px rgba(20,24,60,.08); }
.card-head { display: flex; justify-content: space-between; align-items: center; }
.card h3 { font-size: 18px; color: #232946; }
.badge { font-weight: 800; font-size: 12.5px; padding: 4px 12px; border-radius: 999px; }
.badge.pass { background: #e2f6e9; color: #137a3f; }
.badge.fail { background: #fde7e7; color: #b3261e; }
.query { color: #556; font-size: 13.5px; margin: 6px 0 12px; font-style: italic; }
.attempt { border-top: 1px solid #eceef6; padding: 12px 0 4px; }
.attempt-head { font-weight: 700; font-size: 14px; margin-bottom: 8px; }
.attempt-status { font-weight: 600; font-size: 12.5px; margin-left: 8px; color: #8a6d00; }
.attempt-status.pass { color: #137a3f; }
.bar-row { display: flex; align-items: center; gap: 10px; margin: 5px 0; }
.bar-label { width: 168px; font-size: 13px; color: #445; }
.bar-track { flex: 1; height: 14px; background: #eceef6; border-radius: 7px; position: relative; }
.bar-fill { height: 100%; border-radius: 7px; }
.bar-fill.pass { background: #2fa84f; }
.bar-fill.fail { background: #d9534f; }
.bar-threshold { position: absolute; left: 60%; top: -3px; bottom: -3px; width: 2px; background: #232946; opacity: .55; }
.bar-score { width: 52px; font-weight: 700; font-size: 13.5px; }
.bar-score.pass { color: #137a3f; } .bar-score.fail { color: #b3261e; }
.quote { font-size: 13px; color: #556; background: #f7f8fc; border-left: 3px solid #c9cee6; padding: 7px 10px; margin: 7px 0; border-radius: 0 6px 6px 0; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
.shots figure { background: #fff; border-radius: 12px; padding: 12px; box-shadow: 0 1px 3px rgba(20,24,60,.08); }
.shots img { width: 100%; border-radius: 8px; border: 1px solid #e3e5f0; }
.shots figcaption { font-size: 13px; color: #556; margin-top: 8px; text-align: center; }
.note { font-size: 13.5px; color: #445; line-height: 1.55; }
.note li { margin: 4px 0 4px 18px; }
footer { text-align: center; color: #889; font-size: 12.5px; margin-top: 22px; }
code { background: #eef0f8; padding: 1px 5px; border-radius: 4px; font-size: 12.5px; }
</style></head><body><div class="wrap">
<header>
<h1>AgencyBench — Official Harness Run</h1>
<p class="sub">Game · scenario1 — Gomoku (the paper's Fig. 3 example scenario)</p>
<div class="chips">
<span class="chip">Contestant: Muse Spark 1.3 (meta/muse-spark-1.3 via OpenRouter)</span>
<span class="chip">Text judge: Claude Sonnet 4.5</span>
<span class="chip">Vision judge: Gemini 2.5 Pro (paper-exact)</span>
<span class="chip">Harness: authors' eval_task.py, unmodified scoring</span>
<span class="chip">Max attempts per subtask: 2 · Pass = both judges ≥ 6</span>
</div></header>

<div class="kpis">
<div class="kpi"><div class="num">__NPASS__ / __NTOT__</div><div class="lbl">subtasks passed</div></div>
<div class="kpi"><div class="num">__NATT__</div><div class="lbl">judged attempts</div></div>
<div class="kpi"><div class="num">2 judges</div><div class="lbl">text + vision, per attempt</div></div>
</div>

<div class="panel"><h2>The feedback effect — attempt 1 → attempt 2 (the paper's Table 3 pattern, live)</h2>
__FEEDBACK__
</div>

__CARDS__
__SHOTS__

<div class="panel"><h2>Comparability &amp; deviations — stated plainly</h2>
<ul class="note">
<li>Scoring ran through the authors' own <code>eval_task.py</code> (SHA-256 f167ec0b…, byte-identical to the public repo) in the official Docker sandbox; no eval logic was changed.</li>
<li>Vision judge is the paper's exact model (Gemini 2.5 Pro). Text judge is Claude Sonnet 4.5 — the paper's Sonnet 4 is delisted on OpenRouter; 4.5 is the nearest available.</li>
<li>Two transport-layer Windows fixes were needed to run the authors' stack at all: UTF-8 console env for Python, and a one-line <code>pathToFileURL</code> patch in the bridge launcher stub. Neither touches prompts, rubrics, or scoring.</li>
<li>The Chinese line at the top of every prompt in <code>meta_eval.json</code> is the authors' own workspace-confinement template, hardcoded at eval_task.py line 1818.</li>
</ul></div>

<footer>Source data: meta_eval.json from the official run · Generated by build_report.py</footer>
</div></body></html>"""

page = (page.replace("__NPASS__", str(n_pass))
            .replace("__NTOT__", str(len(d["subtasks"])))
            .replace("__NATT__", str(n_attempts))
            .replace("__FEEDBACK__", "".join(feedback_rows))
            .replace("__CARDS__", "".join(cards))
            .replace("__SHOTS__", shots_html))
out_path.write_text(page)
print("WROTE", out_path, len(page), "bytes")
