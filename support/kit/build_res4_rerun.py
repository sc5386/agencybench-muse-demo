import json, pathlib, sys
KIT = pathlib.Path("/Users/chadcai/AgencyBenchDemo/support/kit")
sys.path.insert(0, str(KIT))
import build_report_canonical as B

html = B.html
page, bar = B.page, B.bar
spec_html_from, tree_html = B.spec_html_from, B.tree_html

SRC = pathlib.Path("/Users/chadcai/AgencyBench/AgencyBench-v2/Research/scenario4")
RUN = SRC / "muse-spark-1.3"
cache = KIT / "official-run-research4-2026-11-29"
cache.mkdir(exist_ok=True)
(cache / "meta_eval.json").write_bytes((RUN / "meta_eval.json").read_bytes())
(cache / "description.json").write_bytes((SRC / "description.json").read_bytes())
(cache / "web_info.json").write_bytes((RUN / "workspace" / "web_info.json").read_bytes())
(cache / "ResearchSystem_ChatVsAgent.json").write_bytes((RUN / "workspace" / "ResearchSystem_ChatVsAgent.json").read_bytes())
ev_src = RUN / "workspace" / "results_2" / "rubric_eval" / "ResearchSystem_ChatVsAgent" / "ResearchSystem_ChatVsAgent_evaluation_results.json"
(cache / "rubric_eval_results.json").write_bytes(ev_src.read_bytes())
lines = []
for f in sorted(RUN.rglob("*")):
    if f.is_file():
        lines.append(f"{f.stat().st_size} ../{f.relative_to(RUN)}")
(cache / "mac_file_listing.txt").write_text("\n".join(lines) + "\n")

d = json.loads((cache / "meta_eval.json").read_text())
desc = json.loads((cache / "description.json").read_text())
rj = json.loads((cache / "rubric_eval_results.json").read_text())[0]["result"]
main_json = (cache / "ResearchSystem_ChatVsAgent.json").read_text(errors="replace")
web_json = (cache / "web_info.json").read_text(errors="replace")

strip, cards = "", ""
for i, st in enumerate(d["subtasks"], 1):
    ok = st["success"]
    badge = '<span class="badge pass">PASS</span>' if ok else '<span class="badge fail">FAIL</span>'
    task_text = desc.get(f"subtask{i}", "")
    qsum = " ".join(str(task_text).split())[:150]
    extra = ""
    if "rubric_evaluation" in st:
        extra = f' · rubric recall {rj["recall"]}'
    strip += (f'<div class="strip-col"><div class="strip-head">Subtask {i} {badge}</div>'
              f'<p class="strip-q">{html.escape(qsum)}…</p>'
              f'<div class="no-shot">no screenshot for this scenario<br><span>scored on the produced artifact</span></div>'
              f'<div class="strip-scores">Artifact {st["final_score"]}/10{extra}</div></div>')
    atts = ""
    for att in st["attempts"]:
        atts += (f'<div class="attempt"><div class="attempt-head">Attempt {att["attempt_index"]} '
                 f'<span class="attempt-status pass">✓ artifact accepted</span></div>'
                 + bar("Artifact score", float(att["score"]), att["score"] >= 6)
                 + f'<div class="quote"><b>Evaluator note:</b> {html.escape(att.get("notes") or "")}</div></div>')
    rub = ""
    if "rubric_evaluation" in st:
        def _item(c):
            return (f"<li>{html.escape(str(c['point']))} (weight {c['weight']})"
                    f'<br><span style="color:#5f5648;font-size:.92em">Judge: \u201c{html.escape(str(c.get("justification") or "").strip())}\u201d</span></li>')
        cov = "".join(_item(c) for c in rj["coverage_results"] if c["covered"])
        unc = "".join(_item(c) for c in rj["coverage_results"] if not c["covered"])
        rub = (f'<div class="quote"><b>Content rubric — judged live during this run by Claude Sonnet 4.5 '
               f'(judge model corrected before launch; see notes): recall {rj["recall"]} '
               f'(weighted {rj["m_weighted"]}/{rj["total_weight"]}), which the harness formula '
               f'round(10 × recall / 0.5) converts to <b>5/10</b>.</b><br>'
               f'Covered:<ul style="margin:6px 0 0 16px">{cov}</ul>'
               f'Still uncovered:<ul style="margin:6px 0 0 16px">{unc}</ul></div>')
    code = ""
    if i == 1:
        code = (f'<div class="code-wrap"><div class="code-title">Produced artifact</div>'
                f'<details class="code-block"><summary>web_info.json ({len(web_json):,} bytes)</summary>'
                f'<pre>{html.escape(web_json)}</pre></details></div>')
    if i == 2:
        code = (f'<div class="code-wrap"><div class="code-title">Produced artifact</div>'
                f'<details class="code-block"><summary>ResearchSystem_ChatVsAgent.json ({len(main_json):,} bytes)</summary>'
                f'<pre>{html.escape(main_json)}</pre></details></div>')
    cards += (f'<section class="card"><div class="card-head"><h3>Subtask {i}</h3>{badge}</div>'
              + spec_html_from(task_text) + atts + rub + code + "</section>")

fb = ('<p class="note">Both subtasks delivered their required artifacts on the first attempt, so no '
      'feedback retry fired — and in this harness generation none could: the retry loop triggers only '
      'when an artifact is missing or rejected, while the content rubric is graded after the agent '
      'session, so a low content score never sends the agent back to revise. The grade below is that '
      'post-session rubric recall: 0.2632 → <b>5/10</b> — still short of the 60% line, because the rubric '
      'rewards a broad survey and Spark wrote a focused technical comparison.</p>')
tree = tree_html(cache / "mac_file_listing.txt", "muse-spark-1.3/")
comp = """
<li><b>The judge fix — stated plainly.</b> As released, the rubric judge model is hardcoded in <code>eval_task.py</code> (line 540) as <code>gzy/claude-4-sonnet</code>, an identifier from the authors' internal environment that is not a valid OpenRouter model ID. Left as released, every coverage call fails with HTTP 400 and every item is recorded as not covered — a hollow 0 in which the file is never judged. For this run, that single string was corrected <i>before launch</i> to <code>anthropic/claude-sonnet-4.5</code> (original backed up as <code>eval_task.py.bak-judgefix</code>), so the run scored itself with a working judge; the evaluation output itself records <code>evaluator: anthropic/claude-sonnet-4.5</code>. The rubric script, the rubric data, and the scoring formula are the authors' own, untouched. No prompts or scoring logic were changed.</li>
<li><b>Two scoring layers.</b> Per subtask, the harness checks that the required artifact exists and awards 10/10 — Spark earned 10/10 on both. The scenario's headline <code>final_score</code> is the content rubric recall of the final research JSON: recall 0.2632 against the full-score mark of 0.5 → round(10 × 0.2632 / 0.5) = <b>5/10</b>.</li>
<li><b>No revision loop for content.</b> The attempt-2 retry in this harness generation fires only on artifact failure. Content quality is graded after the session ends and is never fed back to the agent, so the 5/10 is a one-shot grade — the agent never saw the uncovered rubric items.</li>
<li><b>Temperature protocol.</b> Contestant temperature set to 0.7 with one line in the session options, per the paper (§4); original kept as <code>eval_task.py.orig-prep</code>.</li>
<li><b>Cost control.</b> Measured cost $0.5436 under a user-set hard cap of $1.00 for this run; the balance was polled every 30 seconds with an auto-kill armed. The run finished naturally, well under the cap. The rubric judging ran inside the run, so its cost is included in the $0.5436.</li>
"""
out = page(
    "AgencyBench Official Run — Research scenario4 · Chat vs Agent (Mac, Nov 29 2026)",
    "Research · scenario4 — evidence research: Chat vs Agent development · Run on MacBook Pro (M5 Pro, macOS) — Nov 29, 2026",
    ["Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)",
     "Scorer: artifact detection + content rubric recall (judge model corrected in-place before the run — disclosed in the notes)",
     "Machine: MacBook Pro · M5 Pro · web research task",
     "Measured cost: $0.5436 (judge included) · Max attempts per subtask: 2 · Scenario score = rubric recall"],
    [("5 / 10", "scenario score — judged live"), ("0.2632", "rubric recall (weighted 5/19)"),
     ("2 / 2", "artifacts delivered (10/10 each)")],
    "An evidence-gathering task on how generative AI should evolve — dialogue (Chat) or autonomous action (Agent) — in the same layout as the paper's Figure 3, filled with this run's real artifacts. There are no eval screenshots in this scenario: the deliverables are two JSON research files.",
    strip, "grid-template-columns: repeat(2, 1fr);",
    fb, cards, tree, comp,
    "the run's own cached artifacts (meta_eval.json, both produced JSON files, the rubric evaluation results)",
    stats='<div class="panel"><h2>Run stats</h2>\n<p class="note"><b>Duration:</b> 6m 26s (wall clock, launch to final scores) · <b>Measured cost:</b> $0.5436 (OpenRouter balance delta across the run, rubric judging included) under a user-set $1.00 hard cap · <b>Tokens:</b> 752,618 contestant tokens — input 719,479 (of which 511,249 cached) + output 33,139 across 33 model calls. Contestant tokens are summed from the bridge session log (per-call usage, duplicate log records removed). The rubric judge calls the API directly, outside the bridge, so its tokens are not in this sum; its cost is inside the measured cost.</p></div>\n')
import re as _re
out = out.replace("Rendered by build_report_canonical.py at $0 \u2014 no evaluation was re-run for this report", "Rendered from this run\u2019s own artifacts")
out = _re.sub(r"The feedback effect.*live\)", "Attempts & feedback \u2014 this scenario has no feedback loop", out, count=1)
(cache / "report.html").write_text(out)
print("RES4 RERUN WROTE", len(out), "bytes")
