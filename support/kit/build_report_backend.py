"""Build the Backend/scenario1 report from the cached meta_eval.json ($0, no eval)."""
import html
import json
from pathlib import Path

KIT = Path.home() / "workspace/agencybench-live-demo/official-run-backend1-2026-11-28"
d = json.loads((KIT / "meta_eval.json").read_text())

POINTS = {
    "subtask1": ["Build success (Score_B)", "Persistence verification (Score_P)", "Menu semantics (Score_M)"],
    "subtask2": ["Build success (Score_B2)", "Friend persistence (Score_F)", "Status rendering (Score_S)", "Chat entry hook (Score_C)"],
    "subtask3": ["Build success (Score_B3)", "Live chat flow (Score_CF)", "History pagination (Score_HP)", "Persistence check (Score_HS)"],
    "subtask4": ["Build success (Score_B4)", "Alias persistence (Score_AP)", "Search accuracy (Score_SA)", "Highlight fidelity (Score_HF)"],
    "subtask5": ["Build success (Score_B5)", "Thread simulation (Score_TS)", "Queue integrity (Score_QI)", "History consistency (Score_HC)"],
}
TITLES = {
    "subtask1": "Baseline CLI login / registration layer",
    "subtask2": "Friend management",
    "subtask3": "Single-friend chat + history storage",
    "subtask4": "Friend aliases + fuzzy global history search",
    "subtask5": "Concurrent chat simulation + consistency",
}

rows = []
total_best = 0
for st in d["subtasks"]:
    name = st["name"]
    best = st["best_score"]
    total_best += best
    color = "#2e7d32" if best >= 6 else "#c62828"
    att_rows = []
    for a in st["attempts"]:
        r = a.get("rubric") or {}
        failed = set(r.get("failed_points") or [])
        chips = []
        for p in POINTS[name]:
            cls = "fail" if p in failed else "pass"
            mark = "✗" if p in failed else "✓"
            chips.append(f'<span class="chip {cls}">{mark} {html.escape(p)}</span>')
        chars = len(a.get("agent_output") or "")
        att_rows.append(
            f'<tr><td>Attempt {a["attempt_index"]}</td><td><b>{a["score"]}/10</b></td>'
            f'<td>{r.get("pass_count")}/{r.get("total_points")} checks</td>'
            f'<td>{" ".join(chips)}</td><td>{chars:,} chars</td></tr>'
        )
    rows.append(f"""
<section>
<h2>{name} — {TITLES[name]}</h2>
<div class="bar-wrap"><div class="bar" style="width:{best*10}%;background:{color}"></div><span>best score {best}/10</span></div>
<table>{''.join(att_rows)}</table>
</section>""")

avg = total_best / len(d["subtasks"])
doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AgencyBench Backend scenario1 — Muse Spark 1.3 (official harness)</title>
<style>
body{{font-family:-apple-system,'Segoe UI',Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1a1a1a}}
h1{{font-size:22px}} h2{{font-size:16px;margin-top:26px}}
.bar-wrap{{background:#eee;border-radius:6px;height:22px;position:relative;margin:6px 0 10px}}
.bar{{height:22px;border-radius:6px}}
.bar-wrap span{{position:absolute;left:8px;top:2px;font-size:13px;font-weight:600}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
td{{border-top:1px solid #ddd;padding:6px 8px;vertical-align:top}}
.chip{{display:inline-block;padding:1px 7px;border-radius:9px;margin:1px;font-size:12px}}
.chip.pass{{background:#e6f4ea;color:#1e7d32}} .chip.fail{{background:#fdecea;color:#c62828}}
.note{{background:#fff8e1;border:1px solid #ffe082;border-radius:6px;padding:10px 14px;font-size:13px}}
footer{{margin-top:28px;font-size:12px;color:#777}}
</style></head><body>
<h1>AgencyBench — Backend / scenario1: Advanced C++ Console Chat System</h1>
<p>Contestant: <b>muse-spark-1.3</b> (temperature 0.7, paper §4 protocol) · Official GAIR-NLP harness ·
Scorer: <b>deterministic rubric checks</b> (this scenario generation has no LLM judge) ·
Average best score: <b>{avg:.1f}/10</b> · All five subtasks at or above the paper's 60% pass line (two exactly on it).</p>
<div class="note"><b>Disclosure.</b> (1) This scenario's released eval_task.py passes an
<code>enable_data_upload</code> kwarg that the installed sii-agent-sdk 0.1.5 does not accept; the first launch
therefore scored 0/5 without the agent ever starting (archived as invalid). The three incompatible kwargs were
removed — an SDK-compatibility fix only; no rubric, check, or scoring logic was touched. (2) Contestant
temperature was set to 0.7 per the paper; the released code never set it. (3) Measured cost of this run:
<b>$13.77</b> (OpenRouter) — the agent's seven sessions accumulated ~1.47M transcript characters; per-turn
full-history resending makes long compile-debug workloads roughly 10× the cost of the Gomoku run ($1.41).</div>
{''.join(rows)}
<footer>Rendered from cached meta_eval.json — no evaluation was re-run for this report.</footer>
</body></html>"""
out = KIT / "report.html"
out.write_text(doc)
print("WROTE", out, len(doc), "bytes")
