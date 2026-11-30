#!/usr/bin/env python3
"""Build the FULL Fig. 3-style HTML report for an official AgencyBench run.

Usage: python build_report_full.py <cache-dir> [output.html]
The cache dir must contain:
  meta_eval.json          the harness output
  description.json        the scenario spec (Query / Deliverables / Rubric)
  run/muse-spark-1.3/     the complete pulled run folder (webm excluded)
  mac_file_listing.txt    full file listing of the run folder on the Mac
                          ("<bytes> ./<path>" lines, webm included)

Everything is rendered from cached artifacts — this script spends $0 and
runs no evaluation. Standing rule (user, 2026-11-27/28): every run ends
with a visual report; re-rendering from cache never re-runs an eval.
"""
import json, base64, html, re, sys
from pathlib import Path

cache = Path(sys.argv[1])
out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else cache / "report.html"
run_dir = cache / "run" / "muse-spark-1.3"
d = json.loads((cache / "meta_eval.json").read_text())
desc = json.loads((cache / "description.json").read_text())

INFRA_RE = re.compile(r"timed out|timeout|plan fail|invalid json plan", re.I)

def is_infra(result):
    # A judge result counts as an infrastructure failure only when the
    # failure actually zeroed it: score 0 AND the reason names a sandbox
    # timeout / plan failure. (Score-gating matters: healthy judge text
    # can mention "setTimeout" when reviewing the agent's JavaScript.)
    if not result or float(result.get("score") or 0) != 0:
        return False
    return bool(INFRA_RE.search(result.get("reason") or ""))

def b64img(p):
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()

def passed(v):
    return v is True or v == "True"

def bar(label, score, ok, infra=False):
    pct = float(score) * 10
    cls = "pass" if ok else "fail"
    badge = (' <span class="infra-badge">infrastructure failure — not a judged score</span>'
             if infra else "")
    return (f'<div class="bar-row"><span class="bar-label">{label}</span>'
            f'<div class="bar-track"><div class="bar-fill {cls}" style="width:{pct:.0f}%"></div>'
            f'<div class="bar-threshold"></div></div>'
            f'<span class="bar-score {cls}">{float(score):.0f}/10</span>{badge}</div>')

def split_sections(text):
    parts = {"Query": "", "Deliverables": "", "Rubric": ""}
    cur = None
    for line in text.splitlines():
        m = re.match(r"^(Query|Deliverables|Rubric):\s*$", line.strip())
        if m:
            cur = m.group(1)
            continue
        if cur:
            parts[cur] += line + "\n"
    return {k: v.strip() for k, v in parts.items()}

def attempt_shots(sub, att_idx):
    folder = run_dir / sub / "evalspace" / f"attempt_{att_idx:02d}"
    if not folder.exists():
        return []
    return sorted(folder.glob("*.png"))

def attempt_code(sub, att_idx):
    folder = run_dir / sub / "workspace" / f"attempt_{att_idx:02d}"
    if not folder.exists():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file())

# ---------- summary strip (Fig. 3 echo) + per-subtask cards ----------
strip_cols, cards, feedback_rows = [], [], []
n_pass = 0
n_attempts = 0
for name in sorted(d["subtasks"].keys()):
    sub = d["subtasks"][name]
    n = name.replace("subtask", "")
    atts = sub["attempts"]
    n_attempts += len(atts)
    final = atts[-1]
    ok_final = final["status"] == "pass"
    if ok_final:
        n_pass += 1
    badge = ('<span class="badge pass">PASS</span>' if ok_final
             else '<span class="badge fail">FAIL</span>')
    secs = split_sections(desc.get(name, ""))

    # strip column
    fshots = attempt_shots(name, final["attempt_index"])
    if fshots:
        strip_img = f'<img src="{b64img(fshots[0])}">'
    else:
        strip_img = ('<div class="no-shot">no screenshot captured<br>'
                     '<span>sandbox capture timed out</span></div>')
    qsum = " ".join(secs["Query"].split())[:150]
    strip_cols.append(
        f'<div class="strip-col"><div class="strip-head">Subtask {n} {badge}</div>'
        f'<p class="strip-q">{html.escape(qsum)}…</p>{strip_img}'
        f'<div class="strip-scores">Text {float(final["text_result"]["score"]):.0f}/10 · '
        f'Vision {float(final["vision_result"]["score"]):.0f}/10</div></div>')

    # full card
    spec_html = "".join(
        f'<div class="spec-block"><h4>{k}</h4><pre>{html.escape(v)}</pre></div>'
        for k, v in secs.items() if v)
    att_html = []
    for att in atts:
        tr, vr = att["text_result"], att["vision_result"]
        t_infra, v_infra = is_infra(tr), is_infra(vr)
        shots = attempt_shots(name, att["attempt_index"])
        if shots:
            figs = "".join(
                f'<figure><img src="{b64img(p)}"><figcaption>{html.escape(p.name)}</figcaption></figure>'
                for p in shots)
            shots_html = f'<div class="shots att-shots">{figs}</div>'
        else:
            shots_html = ('<p class="no-shot-note">No eval screenshots captured for this '
                          'attempt (see the vision judge note).</p>')
        code = attempt_code(name, att["attempt_index"])
        code_html = "".join(
            f'<details class="code-block"><summary>{html.escape(p.name)} '
            f'({p.stat().st_size:,} bytes)</summary>'
            f'<pre>{html.escape(p.read_text(errors="replace"))}</pre></details>'
            for p in code)
        att_html.append(
            f'<div class="attempt"><div class="attempt-head">Attempt {att["attempt_index"]} '
            f'<span class="attempt-status {att["status"]}">{"✓ passed" if att["status"] == "pass" else "↻ retry / failed"}</span></div>'
            + shots_html
            + bar("Text · Sonnet 4.5", tr["score"], passed(tr["passed"]), t_infra)
            + f'<div class="quote"><b>Text judge:</b> {html.escape(tr["reason"] or "")}</div>'
            + bar("Vision · Gemini 2.5 Pro", vr["score"], passed(vr["passed"]), v_infra)
            + f'<div class="quote"><b>Vision judge:</b> {html.escape(vr["reason"] or "")}</div>'
            + (f'<div class="code-wrap"><div class="code-title">Workspace code — attempt {att["attempt_index"]}</div>{code_html}</div>' if code_html else "")
            + '</div>')
    cards.append(f'<section class="card"><div class="card-head"><h3>Subtask {n}</h3>{badge}</div>'
                 f'{spec_html}{"".join(att_html)}</section>')
    if len(atts) > 1:
        a1, a2 = atts[0], atts[1]
        dt = float(a2["text_result"]["score"]) - float(a1["text_result"]["score"])
        dv = float(a2["vision_result"]["score"]) - float(a1["vision_result"]["score"])
        feedback_rows.append(
            f'<div class="fb-row"><span>Subtask {n}</span>'
            f'<span>text {float(a1["text_result"]["score"]):.0f} → {float(a2["text_result"]["score"]):.0f} <b>({dt:+.0f})</b></span>'
            f'<span>vision {float(a1["vision_result"]["score"]):.0f} → {float(a2["vision_result"]["score"]):.0f} <b>({dv:+.0f})</b></span></div>')

# ---------- file tree (from the Mac listing, webm included) ----------
listing = (cache / "mac_file_listing.txt").read_text().splitlines()
entries = []
for line in listing:
    m = re.match(r"\s*(\d+)\s+\./(.*)$", line)
    if m:
        entries.append((m.group(2), int(m.group(1))))
entries.sort()
tree_lines = ["muse-spark-1.3/"]
for path, size in entries:
    depth = path.count("/")
    name = path.split("/")[-1]
    mark = " 🎬 video" if name.endswith(".webm") else ""
    tree_lines.append("  " * (depth + 1) + f"{name}  ({size:,} bytes){mark}")
tree_html = f'<div class="panel"><h2>Run folder — complete file tree ({len(entries)} files)</h2><pre class="tree">{html.escape(chr(10).join(tree_lines))}</pre></div>'

# ---------- 3-run comparison ----------
RUNS = [
    ("Windows · Nov 26 · temperature unset (authors' code as released)", "4/5",
     [("4/10", "FAIL"), ("10/10", "PASS"), ("7/6", "PASS"), ("8/6", "PASS"), ("10/6", "PASS")]),
    ("Mac · Nov 28 · temperature unset (authors' code as released)", "3/5",
     [("4/10", "FAIL"), ("10/10", "PASS"), ("7/4", "FAIL"), ("10/8", "PASS"), ("10/6", "PASS")]),
    ("Mac · Nov 28 · temperature LOCKED to the paper (this run)", "3/5",
     [("4/10", "FAIL"), ("10/10", "PASS"), ("9/6", "PASS"), ("9/0", "FAIL"), ("8/6", "PASS")]),
]
comp_rows = ""
for label, total, cells in RUNS:
    tds = "".join(f'<td>{s}<br><span class="{"cmp-pass" if r == "PASS" else "cmp-fail"}">{r}</span></td>' for s, r in cells)
    comp_rows += f'<tr><td class="cmp-label">{label}</td>{tds}<td><b>{total}</b></td></tr>'
comp_table = (f'<table class="cmp"><tr><th>Run</th><th>S1</th><th>S2</th><th>S3</th>'
              f'<th>S4</th><th>S5</th><th>Total</th></tr>{comp_rows}</table>'
              f'<p class="note">Cell = final attempt, text/vision. Same harness, same models, '
              f'same scenario — the differences across rows are rollout + judge variance and, '
              f'in the locked run, two infrastructure failures on subtask 4 (see its card).</p>')

page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AgencyBench Official Run — Gomoku · Temperature-Locked Reproduction (Mac, Nov 28 2026)</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f4f5fa; color: #1c2333; padding: 32px 16px 48px; }
.wrap { max-width: 1180px; margin: 0 auto; }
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
.strip { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin: 16px 0; }
.strip-col { background: #fff; border-radius: 12px; padding: 12px; box-shadow: 0 1px 3px rgba(20,24,60,.08); }
.strip-head { font-weight: 800; font-size: 13.5px; color: #232946; display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.strip-q { font-size: 11.5px; color: #556; line-height: 1.45; min-height: 66px; }
.strip-col img { width: 100%; border-radius: 6px; border: 1px solid #e3e5f0; margin: 8px 0 6px; }
.strip-scores { font-size: 12.5px; font-weight: 700; color: #334; text-align: center; }
.no-shot { background: #fdf3e3; border: 1px dashed #d9a441; color: #8a6d00; border-radius: 6px; text-align: center; padding: 26px 8px; font-size: 12.5px; font-weight: 700; margin: 8px 0 6px; }
.no-shot span { font-weight: 400; font-size: 11.5px; }
.no-shot-note { font-size: 12.5px; color: #8a6d00; background: #fdf3e3; border-radius: 6px; padding: 7px 10px; margin: 8px 0; }
.card { background: #fff; border-radius: 12px; padding: 20px 22px; margin: 14px 0; box-shadow: 0 1px 3px rgba(20,24,60,.08); }
.card-head { display: flex; justify-content: space-between; align-items: center; }
.card h3 { font-size: 18px; color: #232946; }
.badge { font-weight: 800; font-size: 12.5px; padding: 4px 12px; border-radius: 999px; }
.badge.pass { background: #e2f6e9; color: #137a3f; }
.badge.fail { background: #fde7e7; color: #b3261e; }
.spec-block { margin: 10px 0; }
.spec-block h4 { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: #778; margin-bottom: 4px; }
.spec-block pre { white-space: pre-wrap; font-family: inherit; font-size: 13px; color: #445; background: #f7f8fc; border-radius: 8px; padding: 9px 12px; line-height: 1.5; }
.attempt { border-top: 1px solid #eceef6; padding: 12px 0 4px; }
.attempt-head { font-weight: 700; font-size: 14px; margin-bottom: 8px; }
.attempt-status { font-weight: 600; font-size: 12.5px; margin-left: 8px; color: #8a6d00; }
.attempt-status.pass { color: #137a3f; }
.bar-row { display: flex; align-items: center; gap: 10px; margin: 5px 0; flex-wrap: wrap; }
.bar-label { width: 168px; font-size: 13px; color: #445; }
.bar-track { flex: 1; min-width: 180px; height: 14px; background: #eceef6; border-radius: 7px; position: relative; }
.bar-fill { height: 100%; border-radius: 7px; }
.bar-fill.pass { background: #2fa84f; }
.bar-fill.fail { background: #d9534f; }
.bar-threshold { position: absolute; left: 60%; top: -3px; bottom: -3px; width: 2px; background: #232946; opacity: .55; }
.bar-score { width: 52px; font-weight: 700; font-size: 13.5px; }
.bar-score.pass { color: #137a3f; } .bar-score.fail { color: #b3261e; }
.infra-badge { background: #f5a623; color: #4a3200; font-weight: 800; font-size: 11.5px; padding: 3px 9px; border-radius: 999px; }
.quote { font-size: 13px; color: #556; background: #f7f8fc; border-left: 3px solid #c9cee6; padding: 7px 10px; margin: 7px 0; border-radius: 0 6px 6px 0; line-height: 1.55; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 12px 0; }
.shots figure { background: #fbfbfe; border-radius: 12px; padding: 12px; border: 1px solid #eceef6; }
.shots img { width: 100%; border-radius: 8px; border: 1px solid #e3e5f0; }
.shots figcaption { font-size: 13px; color: #556; margin-top: 8px; text-align: center; font-family: ui-monospace, Menlo, monospace; }
.att-shots { grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); }
.code-wrap { margin: 10px 0 6px; }
.code-title { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: #778; margin-bottom: 6px; }
details.code-block { border: 1px solid #e3e5f0; border-radius: 8px; margin: 6px 0; }
details.code-block summary { cursor: pointer; padding: 8px 12px; font-family: ui-monospace, Menlo, monospace; font-size: 12.5px; background: #f7f8fc; border-radius: 8px; }
details.code-block pre { max-height: 480px; overflow: auto; padding: 12px; font-size: 12px; line-height: 1.5; background: #1c2333; color: #dfe5f5; border-radius: 0 0 8px 8px; }
pre.tree { font-family: ui-monospace, Menlo, monospace; font-size: 12px; line-height: 1.6; background: #f7f8fc; border-radius: 8px; padding: 12px 14px; overflow-x: auto; white-space: pre; }
table.cmp { width: 100%; border-collapse: collapse; font-size: 13.5px; margin: 8px 0; }
table.cmp th, table.cmp td { border: 1px solid #e3e5f0; padding: 8px; text-align: center; }
table.cmp th { background: #f7f8fc; color: #232946; }
td.cmp-label { text-align: left; font-weight: 600; }
.cmp-pass { color: #137a3f; font-weight: 800; font-size: 11.5px; }
.cmp-fail { color: #b3261e; font-weight: 800; font-size: 11.5px; }
.note { font-size: 13.5px; color: #445; line-height: 1.55; }
.note li { margin: 4px 0 4px 18px; }
footer { text-align: center; color: #889; font-size: 12.5px; margin-top: 22px; }
code { background: #eef0f8; padding: 1px 5px; border-radius: 4px; font-size: 12.5px; }
</style></head><body><div class="wrap">
<header>
<h1>AgencyBench — Official Harness Run · Temperature-Locked</h1>
<p class="sub">Game · scenario1 — Gomoku (the paper's Fig. 3 example scenario) · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026</p>
<div class="chips">
<span class="chip">Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)</span>
<span class="chip">Text judge: Claude Sonnet 4.5 · temperature 0</span>
<span class="chip">Vision judge: Gemini 2.5 Pro (paper-exact) · temperature 0</span>
<span class="chip">Machine: MacBook Pro · M5 Pro · Colima sandbox</span>
<span class="chip">Measured cost: $1.30 · Max attempts per subtask: 2 · Pass = both judges ≥ 6</span>
</div></header>

<div class="kpis">
<div class="kpi"><div class="num">__NPASS__ / __NTOT__</div><div class="lbl">subtasks passed</div></div>
<div class="kpi"><div class="num">__NATT__</div><div class="lbl">judged attempts</div></div>
<div class="kpi"><div class="num">2 judges</div><div class="lbl">text + vision, per attempt</div></div>
</div>

<div class="panel"><h2>The scenario at a glance — this run's Fig. 3</h2>
<p class="note">Five sequential tasks build one Gomoku game; each column is one subtask with its final attempt's eval screenshot and both judges' final scores — the same layout as the paper's Figure 3, filled with this run's real artifacts.</p>
</div>
<div class="strip">__STRIP__</div>

<div class="panel"><h2>The feedback effect — attempt 1 → attempt 2 (the paper's Table 3 pattern, live)</h2>
__FEEDBACK__
<p class="note" style="margin-top:8px">Subtask 2 is the extreme case: attempt 1 never produced a deliverable (the harness failed to parse the agent's JSON plan), and attempt 2 — built on the returned feedback — scored a clean 10/10. Subtask 4's vision zeros are sandbox screenshot-capture timeouts, not judged quality (see its card).</p>
</div>

__CARDS__
__TREE__

<div class="panel"><h2>Comparability &amp; deviations — stated plainly</h2>
<ul class="note">
<li><b>Temperature protocol (this run's defining change).</b> The paper (§4) runs contestants at temperature 0.7 and judges at temperature 0, but the authors' released <code>eval_task.py</code> never sets either for the contestant or the text judge — only the vision judge is hardcoded to 0 in their code. Two one-line patches align the code with the paper: <code>temperature=0.7</code> added to the contestant's SiiAgentOptions, and <code>temperature=0</code> added to the text judge's completion call. The SDK forwards the option to the bridge and the model API (verified in the SDK/bridge source). Originals kept as <code>eval_task.py.orig</code>. No prompts, rubrics, or scoring logic were touched.</li>
<li>Vision judge is the paper's exact model (Gemini 2.5 Pro). Text judge is Claude Sonnet 4.5 — the paper's Sonnet 4 is delisted on OpenRouter; 4.5 is the nearest available.</li>
<li>Zero platform patches were needed on macOS (the two transport-layer fixes of the Windows run — UTF-8 console env and the bridge <code>pathToFileURL</code> patch — are Windows-only). The harness file is content-identical to the Windows run's copy; only line endings differ (LF here, CRLF in the Windows checkout).</li>
<li><b>Infrastructure failures are marked, not hidden.</b> Attempts with an amber badge had a judge score of 0 because the sandbox timed out capturing screenshots or the harness failed to parse the agent's plan — the deliverable was never actually judged on that axis. Subtask 4's FAIL is entirely of this kind: its text judge scored 9/10 on both attempts.</li>
<li>The Chinese line at the top of every prompt in <code>meta_eval.json</code> is the authors' own workspace-confinement template, hardcoded at eval_task.py line 1818.</li>
<li>Measured cost $1.30 for this run (OpenRouter balance delta across the run window).</li>
</ul>
</div>

<footer>Source data: the run's own cached artifacts (meta_eval.json, evalspace screenshots, workspace code) · Rendered by build_report_full.py at $0 — no evaluation was re-run for this report</footer>
</div></body></html>"""

page = (page.replace("__NPASS__", str(n_pass))
            .replace("__NTOT__", str(len(d["subtasks"])))
            .replace("__NATT__", str(n_attempts))
            .replace("__STRIP__", "".join(strip_cols))
            .replace("__FEEDBACK__", "".join(feedback_rows))
            .replace("__CARDS__", "".join(cards))
            .replace("__TREE__", tree_html)
            .replace("__COMP__", comp_table))
out_path.write_text(page)
print("WROTE", out_path, len(page), "bytes")
