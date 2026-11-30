#!/usr/bin/env python3
"""Build the FULL Fig. 3-style HTML report for a fresh official Gomoku run.

Usage: python3 build_full_report.py <run-folder> <output.html> [cost-str] [date-label]

Reads the harness run folder (muse-spark-1.3) directly on this machine and
renders the same report format as the Nov 28 reports in reports/: summary
strip, per-subtask cards with embedded screenshots, score bars, full judge
reasons, all workspace code, and the complete file tree. Every narrative
line is computed from this run's own meta_eval.json - nothing is carried
over from a previous run. Spends $0; runs no evaluation.
"""
import base64
import html
import json
import re
import sys
from pathlib import Path

run_dir = Path(sys.argv[1])
out_path = Path(sys.argv[2])
cost = sys.argv[3] if len(sys.argv) > 3 else ""
date_label = sys.argv[4] if len(sys.argv) > 4 else ""
duration = sys.argv[5] if len(sys.argv) > 5 else ""

d = json.loads((run_dir / "meta_eval.json").read_text())
desc = json.loads((run_dir.parent / "description.json").read_text())

INFRA_RE = re.compile(r"timed out|timeout|plan fail|invalid json plan", re.I)


def is_infra(result):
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


strip_cols, cards, feedback_rows = [], [], []
n_pass = 0
n_attempts = 0
n_infra = 0
n_retried = 0
for name in sorted(d["subtasks"].keys()):
    sub = d["subtasks"][name]
    n = name.replace("subtask", "")
    atts = sub["attempts"]
    n_attempts += len(atts)
    if len(atts) > 1:
        n_retried += 1
    final = atts[-1]
    ok_final = final["status"] == "pass"
    if ok_final:
        n_pass += 1
    badge = ('<span class="badge pass">PASS</span>' if ok_final
             else '<span class="badge fail">FAIL</span>')
    secs = split_sections(desc.get(name, ""))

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

    spec_html = "".join(
        f'<div class="spec-block"><h4>{k}</h4><pre>{html.escape(v)}</pre></div>'
        for k, v in secs.items() if v)
    att_html = []
    for att in atts:
        tr, vr = att["text_result"], att["vision_result"]
        t_infra, v_infra = is_infra(tr), is_infra(vr)
        n_infra += (1 if t_infra else 0) + (1 if v_infra else 0)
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

# ---------- file tree (walk the run folder; webm listed) ----------
entries = []
for p in sorted(run_dir.rglob("*")):
    if p.is_file():
        entries.append((p.relative_to(run_dir).as_posix(), p.stat().st_size))
tree_lines = ["muse-spark-1.3/"]
for path, size in entries:
    depth = path.count("/")
    nm = path.split("/")[-1]
    mark = " 🎬 video" if nm.endswith(".webm") else ""
    tree_lines.append("  " * (depth + 1) + f"{nm}  ({size:,} bytes){mark}")
tree_html = f'<div class="panel"><h2>Run folder — complete file tree ({len(entries)} files)</h2><pre class="tree">{html.escape(chr(10).join(tree_lines))}</pre></div>'

# ---------- contestant tokens (bridge session log) ----------
# The bridge records per-call usage in .sii/conversation_logs/*.json event
# metadata; each call is written twice (identical duration + tokens), so
# consecutive identical records are counted once. Judges bypass the bridge
# and their usage is not logged anywhere by the harness.
tok_calls = tok_in = tok_out = tok_cached = 0
try:
    seen_keys = []
    for lf in sorted((run_dir / ".sii" / "conversation_logs").glob("*.json")):
        try:
            lj = json.loads(lf.read_text(errors="replace"))
        except Exception:
            continue
        for ev in lj.get("events", []):
            md = ev.get("metadata") if isinstance(ev, dict) else None
            if isinstance(md, dict) and isinstance(md.get("tokens"), dict) and "input" in md["tokens"]:
                tk = md["tokens"]
                key = (md.get("duration_ms"), tk["input"], tk["output"], tk.get("cached", 0))
                seen_keys.append(key)
    ded = []
    for k in seen_keys:
        if not ded or k != ded[-1]:
            ded.append(k)
    tok_calls = len(ded)
    tok_in = sum(k[1] for k in ded)
    tok_out = sum(k[2] for k in ded)
    tok_cached = sum(k[3] for k in ded)
except Exception:
    tok_calls = 0

# ---------- data-driven feedback note ----------
if n_retried == 0:
    fb_note = ('<p class="note" style="margin-top:8px">Every subtask was decided on its first '
               'attempt in this run — the feedback round was never needed.</p>')
else:
    fb_note = ('<p class="note" style="margin-top:8px">A second attempt fires only after a '
               'failure, with both judges\' feedback returned to the agent; the rows above are '
               'this run\'s feedback rounds.</p>')
if n_infra:
    fb_note += (f'<p class="note" style="margin-top:8px">{n_infra} judge result(s) in this run '
                'carry the amber infrastructure badge — a score of 0 caused by a sandbox '
                'capture timeout or a plan-parse failure, not judged quality (see the affected '
                'cards).</p>')
    infra_bullet = ('<li><b>Infrastructure failures are marked, not hidden.</b> Attempts with an '
                    'amber badge had a judge score of 0 because the sandbox timed out capturing '
                    'screenshots or the harness failed to parse the agent\'s plan — the '
                    'deliverable was never actually judged on that axis.</li>')
else:
    infra_bullet = ('<li><b>Zero infrastructure-flagged judge results in this run.</b> Every '
                    'attempt was captured and judged on its merits; every score below is a '
                    'judged result.</li>')

dur_tile = (f'<div class="kpi"><div class="num">{html.escape(duration)}</div>'
            '<div class="lbl">total duration</div></div>') if duration else ""
cost_tile = (f'<div class="kpi"><div class="num">{html.escape(cost)}</div>'
             '<div class="lbl">measured cost</div></div>') if cost else ""
tok_tile = (f'<div class="kpi"><div class="num">{tok_in + tok_out:,}</div>'
            '<div class="lbl">contestant tokens</div></div>') if tok_calls else ""
tok_note = ""
if tok_calls:
    tok_note = (f'<p class="note" style="margin:2px 0 10px">Contestant tokens are summed from the '
                f'bridge session log (per-call usage, duplicate log records removed): {tok_calls} model '
                f'calls · input {tok_in:,} (of which {tok_cached:,} cached) · output {tok_out:,}. '
                f"The two judges' token usage is not recorded by the harness; their cost is "
                f'included in the measured cost.</p>')

cost_chip = ""
cost_bullet = (f'<li>Measured cost {html.escape(cost)} for this run (OpenRouter balance delta '
               'across the run window).</li>') if cost else ""
date_bit = f" — {html.escape(date_label)}" if date_label else ""

STYLE = """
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
.note { font-size: 13.5px; color: #445; line-height: 1.55; }
.note li { margin: 4px 0 4px 18px; }
footer { text-align: center; color: #889; font-size: 12.5px; margin-top: 22px; }
code { background: #eef0f8; padding: 1px 5px; border-radius: 4px; font-size: 12.5px; }
"""

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AgencyBench Official Run — Gomoku (Mac{date_bit})</title>
<style>{STYLE}</style></head><body><div class="wrap">
<header>
<h1>AgencyBench — Official Harness Run</h1>
<p class="sub">Game · scenario1 — Gomoku (the paper's Fig. 3 example scenario) · Run on MacBook Pro (M5 Pro, macOS){date_bit}</p>
<div class="chips">
<span class="chip">Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)</span>
<span class="chip">Text judge: Claude Sonnet 4.5 · temperature 0</span>
<span class="chip">Vision judge: Gemini 2.5 Pro (paper-exact) · temperature 0</span>
<span class="chip">Machine: MacBook Pro · M5 Pro · Colima sandbox</span>
{cost_chip}
<span class="chip">Max attempts per subtask: 2 · Pass = both judges ≥ 6</span>
</div></header>

<div class="kpis" style="grid-template-columns: repeat(5, 1fr)">
<div class="kpi"><div class="num">{n_pass} / {len(d["subtasks"])}</div><div class="lbl">subtasks passed</div></div>
<div class="kpi"><div class="num">{n_attempts}</div><div class="lbl">judged attempts</div></div>
{dur_tile}
{cost_tile}
{tok_tile}
</div>
{tok_note}

<div class="panel"><h2>The scenario at a glance — this run's Fig. 3</h2>
<p class="note">Five sequential tasks build one Gomoku game; each column is one subtask with its final attempt's eval screenshot and both judges' final scores — the same layout as the paper's Figure 3, filled with this run's real artifacts.</p>
</div>
<div class="strip">{"".join(strip_cols)}</div>

<div class="panel"><h2>The feedback effect — attempt 1 → attempt 2 (the paper's Table 3 pattern, live)</h2>
{"".join(feedback_rows)}
{fb_note}
</div>

{"".join(cards)}
{tree_html}

<footer>Source data: the run's own artifacts (meta_eval.json, evalspace screenshots, workspace code) · Rendered by build_full_report.py at $0 — no evaluation was re-run for this report</footer>
</div></body></html>"""

out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(page)
print("WROTE", out_path, len(page), "bytes | pass", n_pass, "/", len(d["subtasks"]),
      "| attempts", n_attempts, "| infra", n_infra)
