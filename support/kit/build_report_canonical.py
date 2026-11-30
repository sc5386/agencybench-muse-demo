#!/usr/bin/env python3
"""Render Code/scenario2 and Backend/scenario1 reports in the canonical
build_report_full.py format (identical CSS + page skeleton), from cached
artifacts only — $0, no evaluation is re-run.

Usage: python build_report_canonical.py [code2|backend|all]
"""
import html, json, re, sys
from pathlib import Path

KIT = Path(__file__).parent
FULL = (KIT / "build_report_full.py").read_text()
CSS = FULL.split("<style>\n", 1)[1].split("\n</style>", 1)[0]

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
    for line in str(text).splitlines():
        m = re.match(r"^(Query|Deliverables|Rubric):\s*$", line.strip())
        if m:
            cur = m.group(1)
            continue
        if cur:
            parts[cur] += line + "\n"
    return {k: v.strip() for k, v in parts.items()}

def spec_html_from(text):
    secs = split_sections(text)
    if any(secs.values()):
        return "".join(
            f'<div class="spec-block"><h4>{k}</h4><pre>{html.escape(v)}</pre></div>'
            for k, v in secs.items() if v)
    return (f'<div class="spec-block"><h4>Task</h4><pre>{html.escape(str(text).strip())}</pre></div>')

def tree_html(listing_path, root_label, extra_lines=None):
    entries = []
    for line in Path(listing_path).read_text().splitlines():
        m = re.match(r"\s*(\d+)\s+\.\./(.*)$", line) or re.match(r"\s*(\d+)\s+\./(.*)$", line)
        if m:
            entries.append((m.group(2), int(m.group(1))))
    entries.sort()
    lines = [root_label]
    for path, size in entries:
        depth = path.count("/")
        name = path.split("/")[-1]
        lines.append("  " * (depth + 1) + f"{name}  ({size:,} bytes)")
    if extra_lines:
        lines += extra_lines
    return (f'<div class="panel"><h2>Run folder — complete file tree '
            f'({len(entries)} files)</h2><pre class="tree">'
            f'{html.escape(chr(10).join(lines))}</pre></div>')

def page(title, sub, chips, kpis, glance_note, strip, strip_style,
         feedback_inner, cards, tree, comp_lis, footer_src, stats=""):
    chips_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    kpi_html = "".join(
        f'<div class="kpi"><div class="num">{n}</div><div class="lbl">{l}</div></div>'
        for n, l in kpis)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
{CSS}
</style></head><body><div class="wrap">
<header>
<h1>AgencyBench — Official Harness Run · Temperature-Locked</h1>
<p class="sub">{sub}</p>
<div class="chips">
{chips_html}
</div></header>

<div class="kpis">
{kpi_html}
</div>
{stats}

<div class="panel"><h2>The scenario at a glance — this run's Fig. 3</h2>
<p class="note">{glance_note}</p>
</div>
<div class="strip" style="{strip_style}">{strip}</div>

<div class="panel"><h2>The feedback effect — attempt 1 → attempt 2 (the paper's Table 3 pattern, live)</h2>
{feedback_inner}
</div>

{cards}
{tree}

<footer>Source data: {footer_src} · Rendered by build_report_canonical.py at $0 — no evaluation was re-run for this report</footer>
</div></body></html>"""

# ================= Code / scenario2 =================
def build_code2():
    cache = KIT / "official-run-code2-2026-11-28"
    d = json.loads((cache / "meta_eval.json").read_text())
    desc = json.loads((cache / "description.json").read_text())
    st = d["subtasks"][0]
    a1, a2 = st["attempts"][0], st["attempts"][1]
    diff1 = (cache / "patch_attempt1.diff").read_text(errors="replace")
    diff2 = (cache / "patch_attempt2.diff").read_text(errors="replace")
    task_text = desc.get("subtask1", "")
    qsum = " ".join(str(task_text).split())[:150]
    badge = '<span class="badge fail">FAIL</span>'
    strip = (
        f'<div class="strip-col"><div class="strip-head">Subtask 1 {badge}</div>'
        f'<p class="strip-q">{html.escape(qsum)}…</p>'
        f'<div class="no-shot">no screenshot for this scenario<br>'
        f'<span>judged on the git diff vs the ground-truth PR</span></div>'
        f'<div class="strip-scores">Judge {float(a2["judge_score"]) * 10:.0f}/10 · final attempt</div></div>')
    fb = (
        f'<div class="fb-row"><span>Subtask 1</span>'
        f'<span>judge {float(a1["judge_score"]) * 10:.0f} → {float(a2["judge_score"]) * 10:.0f} '
        f'<b>({float(a2["judge_score"]) * 10 - float(a1["judge_score"]) * 10:+.0f})</b></span></div>'
        f'<p class="note" style="margin-top:8px">The +3 is not a normal feedback gain: attempt 1\'s 0 was never a judged score \u2014 the judge\'s own reply was truncated by the harness\'s 512-token cap before it could emit its verdict (its analysis had marked all five requirements DONE). Attempt 2\'s 3/10 is the first real judged score \u2014 and it penalizes the Qdrant implementation the task explicitly requested, because the ground-truth PR does not contain it.</p>')
    def att_block(att, diff, infra):
        score10 = float(att["judge_score"]) * 10
        nfiles = diff.count("diff --git")
        return (
            f'<div class="attempt"><div class="attempt-head">Attempt {att["attempt_index"]} '
            f'<span class="attempt-status">↻ retry / failed</span></div>'
            + bar("Judge · Sonnet 4.5", score10, score10 >= 6, infra)
            + f'<div class="quote"><b>Judge:</b> {html.escape(att["judge_comment"] or "")}</div>'
            + f'<div class="code-wrap"><div class="code-title">Patch — attempt {att["attempt_index"]} '
              f'({att["diff_lines"]} diff lines · {nfiles} files)</div>'
              f'<details class="code-block"><summary>patch_{att["attempt_index"]}.diff '
              f'({len(diff):,} bytes)</summary><pre>{html.escape(diff)}</pre></details></div>'
            + '</div>')
    card = (
        f'<section class="card"><div class="card-head"><h3>Subtask 1</h3>{badge}</div>'
        + spec_html_from(task_text)
        + att_block(a1, diff1, True)
        + att_block(a2, diff2, False)
        + '</section>')
    tree = tree_html(cache / "mac_file_listing.txt", "muse-spark-1.3/",
                     ["  autogen/  (173 files — the cloned microsoft/autogen target repo, contents omitted)"])
    comp = """
<li><b>Temperature protocol.</b> Contestant temperature set to 0.7 with one line in the contestant's SiiAgentOptions, per the paper (§4); the judge temperature in this harness generation is hardcoded 0 by the authors and needed no patch. Original kept as <code>eval_task.py.orig-prep</code>. No prompts, rubrics, or scoring logic were touched.</li>
<li><b>The shipped .env template could not judge at all.</b> Its judge slots were placeholders (JUDGE_MODEL "your_text_eval_model_name", a placeholder key and base URL). They were replaced before launch with the real judge — Claude Sonnet 4.5 via OpenRouter — the same text judge as the other runs. The contestant system prompt was left exactly as shipped: "You are a helpful assistant."</li>
<li><b>Judge truncation — the authors' setting, reported not patched.</b> This harness generation caps judge replies at <code>max_tokens: 512</code>. Attempt 1's judge analysis exceeded it, the score JSON was never emitted, and the harness recorded 0.0 ("Unable to parse judge JSON"). The cap was NOT raised for this run; the failure is shown as an infrastructure failure in the card above.</li>
<li><b>Scoring scale.</b> This generation scores 0–1 against the ground-truth PR with a pass threshold of 0.6 (the scenario template's own setting); bars in this report render it ×10 to match the /10 presentation of the other runs in this set.</li>
<li>The SDK bridge reader-limit patch (64 KB → 64 MB, venv site-packages, from the Nov 28 Game work) was in effect, as for all Mac runs.</li>
<li><b>Cost control.</b> Measured cost $1.3435 (OpenRouter balance delta). The run was launched under a user-set hard cap of $1.50 with the balance polled every 30 seconds and an auto-kill armed; it finished naturally at ~17:25 ET, under the cap.</li>"""
    out = page(
        "AgencyBench Official Run — Code scenario2 · microsoft/autogen (Mac, Nov 28 2026)",
        "Code · scenario2 — microsoft/autogen real-repo modification · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026",
        ["Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)",
         "Judge: Claude Sonnet 4.5 · temperature 0 · scores the git diff against the ground-truth PR",
         "Machine: MacBook Pro · M5 Pro · no sandbox (repo task)",
         "Measured cost: $1.3435 · Max attempts per subtask: 2 · Pass = judge ≥ 0.6"],
        [("0 / 1", "subtasks passed"), ("2", "judged attempts"),
         ("1 judge", "diff judge, per attempt")],
        "One repository task, judged on the produced git diff — the same layout as the paper's Figure 3, filled with this run's real artifacts. There are no eval screenshots in this scenario: the deliverable is a patch.",
        strip, "grid-template-columns: 340px;",
        fb, card, tree, comp,
        "the run's own cached artifacts (meta_eval.json, patch diffs)")
    (cache / "report.html").write_text(out)
    print("CODE2 WROTE", len(out), "bytes")

# ================= Backend / scenario1 =================
def build_backend():
    cache = KIT / "official-run-backend1-2026-11-28"
    d = json.loads((cache / "meta_eval.json").read_text())
    desc = json.loads((cache / "description.json").read_text())
    subs = d["subtasks"]
    strip_cols, cards, fb_rows = [], [], []
    n_pass, n_att = 0, 0
    for i, s in enumerate(subs, 1):
        atts = s["attempts"]
        n_att += len(atts)
        best = float(s["best_score"])
        ok = best >= 6
        if ok:
            n_pass += 1
        badge = ('<span class="badge pass">PASS</span>' if ok
                 else '<span class="badge fail">FAIL</span>')
        text = desc.get(f"subtask{i}", "")
        secs = split_sections(text)
        q = secs["Query"] or str(text)
        qsum = " ".join(q.split())[:150]
        strip_cols.append(
            f'<div class="strip-col"><div class="strip-head">Subtask {i} {badge}</div>'
            f'<p class="strip-q">{html.escape(qsum)}…</p>'
            f'<div class="no-shot">no screenshot for this scenario<br>'
            f'<span>deterministic rubric scorer — no LLM judge</span></div>'
            f'<div class="strip-scores">Rubric {best:.0f}/10 · best attempt</div></div>')
        att_html = []
        for att in atts:
            sc = float(att["score"])
            rub = att.get("rubric", {})
            failed = rub.get("failed_points", [])
            if failed:
                names = "; ".join(
                    str(x.get("name", x)) if isinstance(x, dict) else str(x)
                    for x in failed)
                quote = f'<b>Failed rubric checks:</b> {html.escape(names)}'
            else:
                quote = '<b>Failed rubric checks:</b> none — all checks passed.'
            fbk = str(att.get("feedback") or "").strip()
            if fbk:
                quote += f'<br><b>Harness feedback:</b> {html.escape(fbk[:600])}'
            att_html.append(
                f'<div class="attempt"><div class="attempt-head">Attempt {att["attempt_index"]} '
                f'<span class="attempt-status {"pass" if sc >= 6 else ""}">'
                f'{"✓ at/above the 60% line" if sc >= 6 else "↻ retry / below the line"}</span></div>'
                + bar("Rubric scorer", sc, sc >= 6)
                + f'<div class="quote">{quote}</div>'
                + '</div>')
        cards.append(
            f'<section class="card"><div class="card-head"><h3>Subtask {i}</h3>{badge}</div>'
            + spec_html_from(text) + "".join(att_html) + '</section>')
        if len(atts) > 1:
            a1, a2 = atts[0], atts[1]
            delta = float(a2["score"]) - float(a1["score"])
            fb_rows.append(
                f'<div class="fb-row"><span>Subtask {i}</span>'
                f'<span>rubric {float(a1["score"]):.0f} → {float(a2["score"]):.0f} '
                f'<b>({delta:+.0f})</b></span></div>')
    final_dir = cache / "code" / "final"
    code_files = sorted(p for p in final_dir.rglob("*") if p.is_file())
    code_html = "".join(
        f'<details class="code-block"><summary>{html.escape(str(p.relative_to(final_dir)))} '
        f'({p.stat().st_size:,} bytes)</summary>'
        f'<pre>{html.escape(p.read_text(errors="replace"))}</pre></details>'
        for p in code_files)
    cards.append(
        '<section class="card"><div class="card-head"><h3>Final deliverable — the complete C++ system</h3></div>'
        '<p class="note">One persistent agent session built the system across all five subtasks; this is its end state after subtask 5 (1,656 lines).</p>'
        f'<div class="code-wrap"><div class="code-title">Final code</div>{code_html}</div></section>')
    fb = "".join(fb_rows) + (
        '<p class="note" style="margin-top:8px">Only subtasks 2 and 4 needed a second attempt; both improved or held on rubric points but landed exactly on the 60% line — the same rubric checks failed again on the retry (see their cards).</p>')
    tree = tree_html(cache / "mac_file_listing.txt", "meta_muse-spark-1.3/")
    comp = """
<li><b>A different harness generation.</b> Backend's released <code>eval_task.py</code> (1,288 lines) runs ONE persistent agent session for the whole scenario, has no sandbox and no LLM judge — scoring is a deterministic rubric evaluator that builds the program and asserts scripted scenarios. The judge keys in its .env are unused by its code.</li>
<li><b>Compatibility fix (authors' code crashes as released).</b> The released file passes <code>enable_data_upload=False</code> to the agent options, which the installed sii-agent-sdk 0.1.5 rejects; the first launch auto-scored 0/5 in ~20 s at ~$0 (archived). Removing the 3 unsupported kwargs — compatibility only, no scoring logic — made it run.</li>
<li><b>Temperature protocol.</b> Contestant temperature set to 0.7 at both SiiAgentOptions sites, per the paper (§4). There is no judge temperature to set (no LLM judge).</li>
<li><b>What the run cost, and why.</b> Measured cost $13.77 (official OpenRouter ledger for the run window: 272 requests, 45.7M prompt tokens of which ~89% were cached, 355K output tokens). One persistent session resends the full history every turn, and the agent rewrote whole files inside patch scripts — volume, not rates, drove the bill. This run predates the standing rule it produced: every later paid run requires a user-set hard cap with balance polling and auto-kill.</li>
<li>The contestant system prompt was left exactly as shipped: "You are a helpful assistant." The memory-bank tools were never used in this run (0 calls) — see the demo Q&amp;A brief for the verified mechanism.</li>"""
    out = page(
        "AgencyBench Official Run — Backend scenario1 · C++ Console Chat System (Mac, Nov 28 2026)",
        "Backend · scenario1 — Advanced C++ Console Chat System · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026",
        ["Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)",
         "Scorer: deterministic rubric evaluator · no LLM judge",
         "Machine: MacBook Pro · M5 Pro · no sandbox (persistent single session)",
         "Measured cost: $13.77 · Max attempts per subtask: 2 · Pass line = rubric ≥ 6/10"],
        [(f"{n_pass} / {len(subs)}", "subtasks at/above the 60% line"),
         (str(n_att), "judged attempts"),
         ("rubric", "deterministic scorer — no LLM judge")],
        "Five sequential subtasks build one C++ chat system in a single persistent session; each column is one subtask with its best rubric score — the same layout as the paper's Figure 3, filled with this run's real artifacts. There are no eval screenshots in this scenario: the scorer builds and exercises the program.",
        "".join(strip_cols), "",
        fb, "".join(cards), tree, comp,
        "the run's own cached artifacts (meta_eval.json, final code)", stats='<div class="panel"><h2>Run stats</h2>\n<p class="note"><b>Duration:</b> 45m 59s (wall clock, launch to final scores) · <b>Measured cost:</b> $13.77 (OpenRouter balance delta) · <b>Tokens:</b> 46,341,360 contestant tokens — input 45,985,982 (of which 40,756,646 cached) + output 355,378 across 273 model calls. Summed from the bridge session log (per-call usage, duplicate log records removed) — this generation of the harness pins the agent session\'s working directory to the scenario folder (cwd=SCRIPT_DIR in eval_task.py), so the log lives at the scenario root, not inside the run folder. The figures match the run\'s OpenRouter activity record (272 requests, prompt 45.7M of which 40.8M cached, completion 355K; the same record the $13.77 decomposes from: $6.12 cached input + $6.13 uncached input + $1.51 output). This scenario has no LLM judge; scoring is deterministic.</p></div>\n')
    (cache / "report.html").write_text(out)
    print("BACKEND WROTE", len(out), "bytes")

# ================= Code / scenario6 =================
def build_code6():
    cache = KIT / "official-run-code6-2026-11-28"
    d = json.loads((cache / "meta_eval.json").read_text())
    desc = json.loads((cache / "description.json").read_text())
    st = d["subtasks"][0]
    att = st["attempts"][0]
    eq = (cache / "equation_final.py").read_text(errors="replace")
    task_text = desc.get("subtask1", "")
    qsum = " ".join(str(task_text).split())[:150]
    badge = '<span class="badge pass">PASS</span>'
    strip = (
        f'<div class="strip-col"><div class="strip-head">Subtask 1 {badge}</div>'
        f'<p class="strip-q">{html.escape(qsum)}…</p>'
        f'<div class="no-shot">no screenshot for this scenario<br>'
        f'<span>scored programmatically on training loss</span></div>'
        f'<div class="strip-scores">Loss {att["loss"]:.2e} · target &lt; 1e-7</div></div>')
    fb = ('<p class="note">No second attempt was needed — attempt 1 already beat the loss '
          'target by five orders of magnitude, so the feedback loop never fired.</p>')
    quote = (f'<b>Evaluator note:</b> {html.escape(att["notes"] or "")}<br>'
             f'<b>Agent\'s own summary:</b> {html.escape(att["comment"] or "")}<br>'
             f'<b>Recovered equation:</b> <code>{html.escape(att["equation"] or "")}</code>')
    card = (
        f'<section class="card"><div class="card-head"><h3>Subtask 1</h3>{badge}</div>'
        + spec_html_from(task_text)
        + f'<div class="attempt"><div class="attempt-head">Attempt 1 '
          f'<span class="attempt-status pass">✓ passed</span></div>'
        + bar("Programmatic score", float(d["final_score"]), True)
        + f'<div class="quote">{quote}</div>'
        + f'<div class="code-wrap"><div class="code-title">Workspace code — final</div>'
          f'<details class="code-block"><summary>equation.py ({len(eq):,} bytes)</summary>'
          f'<pre>{html.escape(eq)}</pre></details></div>'
        + '</div></section>')
    tree = tree_html(cache / "mac_file_listing.txt", "muse-spark-1.3/")
    comp = """
<li><b>No LLM judge exists in this scenario.</b> Scoring is programmatic: the evaluator reads the agent's <code>subtask1_result.json</code> and compares the reported training loss against the scenario threshold (1e-7 for this subtask). There is no judge prompt and no judge token cap anywhere in this harness generation — verified by grep: <code>max_tokens</code> does not occur in its <code>eval_task.py</code>. (The 512-token judge cap that truncated Code/scenario2 exists only in that sibling generation, Code scenarios 2–3.)</li>
<li><b>Temperature protocol.</b> Contestant temperature set to 0.7 with one line in the options builder, per the paper (§4); original kept as <code>eval_task.py.orig-prep</code>. No prompts, thresholds, or scoring logic were touched.</li>
<li><b>The shipped .env template was all placeholders</b> (model "your_evaluated_model_name", a placeholder key, base URL and username). The real configuration was installed from the same configured profile as the other runs; the template's own task settings (attempt limit 2, loss thresholds) were preserved.</li>
<li>The SDK bridge reader-limit patch (64 KB → 64 MB, venv site-packages, from the Nov 28 Game work) was in effect, as for all Mac runs. The contestant system prompt was left exactly as shipped: "You are a helpful assistant."</li>
<li>One early tool call inside the session hit a <code>ModuleNotFoundError</code> (pandas) in a one-off interpreter invocation; the session continued and all subsequent evaluations ran normally. Recorded here because it is visible in the run log; it did not affect the result.</li>
<li><b>Cost control.</b> Measured cost $0.1049 (OpenRouter balance delta). The run was launched under a user-set hard cap of $2.00 with the balance polled every 30 seconds and an auto-kill armed; it finished naturally in about two minutes, far under the cap.</li>"""
    out = page(
        "AgencyBench Official Run — Code scenario6 · Function-Structure Discovery (Mac, Nov 28 2026)",
        "Code · scenario6 — mathematical function-structure discovery · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026",
        ["Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)",
         "Scorer: programmatic — training loss vs threshold · no LLM judge",
         "Machine: MacBook Pro · M5 Pro · no sandbox (workspace task)",
         "Measured cost: $0.1049 · Max attempts per subtask: 2 · Pass = loss &lt; 1e-7"],
        [("1 / 1", "subtasks passed"), ("1", "judged attempts"),
         ("0 judges", "programmatic scorer — no LLM judge")],
        "One discovery task: recover the mathematical structure behind a dataset and drive the training loss below 1e-7 — the same layout as the paper's Figure 3, filled with this run's real artifacts. There are no eval screenshots in this scenario: the deliverable is an equation.",
        strip, "grid-template-columns: 340px;",
        fb, card, tree, comp,
        "the run's own cached artifacts (meta_eval.json, equation.py, result file)", stats='<div class="panel"><h2>Run stats</h2>\n<p class="note"><b>Duration:</b> 1m 15s (wall clock, launch to final scores) · <b>Measured cost:</b> $0.1049 (OpenRouter balance delta) · <b>Tokens:</b> 274,753 contestant tokens — input 271,510 (of which 225,725 cached) + output 3,243 across 13 model calls. Contestant tokens are summed from the bridge session log (per-call usage, duplicate log records removed). The judges\' token usage is not recorded by the harness; their cost is included in the measured cost.</p></div>\n')
    (cache / "report.html").write_text(out)
    print("CODE6 WROTE", len(out), "bytes")

# ================= MCP / scenario2 =================
def build_mcp2():
    cache = KIT / "official-run-mcp2-2026-11-28"
    d = json.loads((cache / "meta_eval.json").read_text())
    npass = sum(1 for s in d["subtasks"] if s["success"])
    nattempts = sum(s["total_attempts"] for s in d["subtasks"])
    strip, cards = "", ""
    for i, st in enumerate(d["subtasks"], 1):
        ok = st["success"]
        badge = '<span class="badge pass">PASS</span>' if ok else '<span class="badge fail">FAIL</span>'
        instr = (st["instructions"] or "").replace("\\n", "\n")
        goal = " ".join(instr.split("Goal:")[-1].split())[:110] if "Goal:" in instr else " ".join(instr.split())[:110]
        vm = st["attempts"][-1].get("validator_message") or ""
        strip += (f'<div class="strip-col"><div class="strip-head">Subtask {i} {badge}</div>'
                  f'<p class="strip-q">{html.escape(goal)}…</p>'
                  f'<div class="no-shot">no screenshot for this scenario<br><span>validated on the filesystem</span></div>'
                  f'<div class="strip-scores">{html.escape(vm[:60])}</div></div>')
        atts = ""
        for att in st["attempts"]:
            aok = att["success"]
            excerpt = " ".join((att.get("assistant_response_excerpt") or "").split())[:420]
            atts += (f'<div class="attempt"><div class="attempt-head">Attempt {att["attempt_index"]} '
                     f'<span class="attempt-status {"pass" if aok else "fail"}">{"✓ passed" if aok else "✗ failed"}</span></div>'
                     + bar("Workspace validation", 10 if aok else 0, aok)
                     + f'<div class="quote"><b>Validator:</b> {html.escape(att.get("validator_message") or "")}</div>'
                     + (f'<div class="quote"><b>Session excerpt:</b> {html.escape(excerpt)}…</div>' if excerpt else "")
                     + "</div>")
        cards += (f'<section class="card"><div class="card-head"><h3>Subtask {i}</h3>{badge}</div>'
                  + spec_html_from(instr) + atts + "</section>")
    fb = ('<p class="note">Every subtask passed its filesystem validator on the first attempt, '
          'so the feedback loop never fired.</p>')
    tree = tree_html(cache / "mac_file_listing.txt", "muse-spark-1.3/")
    comp = """
<li><b>No LLM judge exists in this scenario.</b> Each subtask is scored by a programmatic validator that inspects the resulting workspace (directory skeleton, file placement, renames, deletion of the legacy tree). There is no judge prompt and no token cap anywhere in this harness generation — <code>max_tokens</code> does not occur in its <code>eval_task.py</code>.</li>
<li><b>Temperature protocol.</b> Contestant temperature set to 0.7 with one line in the options builder, per the paper (§4); original kept as <code>eval_task.py.orig-prep</code>. No task text, validators, or thresholds were touched.</li>
<li><b>The shipped .env template was all placeholders</b> (model, key, base URL, username). The real configuration was installed from the same configured profile as the other runs. The template also carries GitHub MCP keys (MCP_GITHUB_TOKEN, GITHUB_EVAL_ORG, GITHUB_REPO) — they are dead config here: <code>eval_task.py</code> never references them, and all five subtasks are local file operations despite the category name.</li>
<li>One infrastructure incident, disclosed: the bridge process exited unexpectedly once mid-run and the harness restarted the session ("SII bridge exited unexpectedly" in the run log). All five subtasks still passed on their first attempts.</li>
<li>The SDK bridge reader-limit patch (64 KB → 64 MB, venv site-packages, from the Nov 28 Game work) was in effect, as for all Mac runs. The contestant system prompt was left exactly as shipped: "You are a helpful assistant."</li>
<li><b>Cost control.</b> Measured cost $0.1740 (OpenRouter balance delta). This run shared a user-set combined hard cap of $2.00 with the Research/scenario4 run that followed it; the balance was polled every 30 seconds with an auto-kill armed. It finished naturally, far under the cap.</li>"""
    out = page(
        "AgencyBench Official Run — MCP scenario2 · Workspace Reorganization (Mac, Nov 28 2026)",
        "MCP · scenario2 — workspace reorganization in five file-operation steps · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026",
        ["Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)",
         "Scorer: programmatic workspace validators · no LLM judge",
         "Machine: MacBook Pro · M5 Pro · no sandbox (local file operations)",
         "Measured cost: $0.1740 · Max attempts per subtask: 2 · Pass = validator acceptance"],
        [(f"{npass} / {len(d['subtasks'])}", "subtasks passed"), (str(nattempts), "judged attempts"),
         ("0 judges", "programmatic validators — no LLM judge")],
        "Five file-operation steps that reorganize a legacy desktop tree into a specified workspace_v2 layout — the same layout as the paper's Figure 3, filled with this run's real artifacts. There are no eval screenshots in this scenario: the deliverable is the reorganized tree itself.",
        strip, "grid-template-columns: repeat(5, 1fr);",
        fb, cards, tree, comp,
        "the run's own cached artifacts (meta_eval.json, validator messages, session excerpts)", stats='<div class="panel"><h2>Run stats</h2>\n<p class="note"><b>Duration:</b> 2m 12s (wall clock, launch to final scores) · <b>Measured cost:</b> $0.1740 (OpenRouter balance delta) · <b>Tokens:</b> 320,260 contestant tokens — input 304,803 (of which 232,601 cached) + output 15,457 across 42 model calls. Contestant tokens are summed from the bridge session log (per-call usage, duplicate log records removed). The judges\' token usage is not recorded by the harness; their cost is included in the measured cost.</p></div>\n')
    (cache / "report.html").write_text(out)
    print("MCP2 WROTE", len(out), "bytes")

# ================= Research / scenario4 =================
def build_res4():
    cache = KIT / "official-run-research4-2026-11-28"
    d = json.loads((cache / "meta_eval.json").read_text())
    desc = json.loads((cache / "description.json").read_text())
    rj = json.loads((cache / "rubric_rejudge_results.json").read_text())[0]["result"]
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
            extra = f' · official recall 0.0 · corrected recall {rj["recall"]}'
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
            cov = "".join(f"<li>{html.escape(str(c['point']))} (weight {c['weight']})</li>" for c in rj["coverage_results"] if c["covered"])
            unc = "".join(f"<li>{html.escape(str(c['point']))} (weight {c['weight']})</li>" for c in rj["coverage_results"] if not c["covered"])
            rub = (f'<div class="quote"><b>Content rubric — official recall 0.0 (judge never ran; see below). '
                   f'Corrected re-judge with a working judge (Claude Sonnet 4.5): recall {rj["recall"]} '
                   f'(weighted {rj["m_weighted"]}/{rj["total_weight"]}), which the harness formula '
                   f'round(10 × recall / 0.5) converts to <b>4/10</b>.</b><br>'
                   f'Covered on re-judge:<ul style="margin:6px 0 0 16px">{cov}</ul>'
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
          'feedback retry fired. The scenario grade is the content rubric recall of the final research file. '
          'As recorded, that grade was 0 — but the rubric judge never ran (its model ID is hardcoded in the '
          'released harness to a model that does not exist; every call was rejected). Re-judging the identical '
          'file with a working judge gives recall 0.2105 → <b>4/10</b>: a genuine fail against the 60% line, '
          'but a judged one. Both numbers are shown below, labeled.</p>')
    tree = tree_html(cache / "mac_file_listing.txt", "muse-spark-1.3/")
    comp = """
<li><b>Two scoring layers, and a broken judge — stated plainly.</b> Per subtask, the harness checks that the required artifact exists and awards 10/10 — Spark earned 10/10 on both. The scenario's headline <code>final_score</code> is the content rubric recall of the final research JSON (full-score mark 0.5). As released, the rubric script's judge model is hardcoded in <code>eval_task.py</code> (line 540) as <code>gzy/claude-4-sonnet</code> — an identifier from the authors' internal environment, not a valid OpenRouter model ID. All 16 coverage calls failed with HTTP 400 ("not a valid model ID", 80 error lines in the run log) and the script recorded every errored item as not covered, so the official record shows recall 0.0 and final score 0. <b>The file was never judged in the official run.</b></li>
<li><b>Corrected re-judge (user-approved, disclosed).</b> The identical produced file was re-scored with the authors' own rubric script and rubric data, changing only the judge model to a valid one (Claude Sonnet 4.5). Result: recall <b>0.2105</b> (weighted 4/19; 3 points covered — the Chat/Agent framework distinction, tool use, and action execution), which the harness's own formula converts to <b>4/10</b>. The agent was not re-run and <code>meta_eval.json</code> is unchanged: the official record remains 0, and 4/10 is the corrected-judge reading of the same artifact. Re-judge cost: $0.1073.</li>
<li><b>Temperature protocol.</b> Contestant temperature set to 0.7 with one line in the session options, per the paper (§4); original kept as <code>eval_task.py.orig-prep</code>. No prompts, rubrics, or scoring logic were touched.</li>
<li><b>The shipped .env template was all placeholders</b> (model, key, base URL, username). The real configuration was installed from the same configured profile as the other runs; the template's own task settings were preserved. The broken judge model is a code literal, not an .env setting, so no run configuration could have avoided it.</li>
<li>The SDK bridge reader-limit patch (64 KB → 64 MB, venv site-packages, from the Nov 28 Game work) was in effect, as for all Mac runs. The contestant system prompt was left exactly as shipped: "You are a helpful assistant."</li>
<li><b>Cost control.</b> Agent run $0.1989 under a user-set combined hard cap of $2.00 shared with the MCP/scenario2 run (combined $0.3729, balance polled every 30 seconds with an auto-kill armed); the rubric re-judge added $0.1073 under its own user approval.</li>"""
    out = page(
        "AgencyBench Official Run — Research scenario4 · Chat vs Agent (Mac, Nov 28 2026)",
        "Research · scenario4 — evidence research: Chat vs Agent development · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026",
        ["Contestant: Muse Spark 1.3 via OpenRouter · temperature 0.7 (paper protocol)",
         "Scorer: artifact detection + content rubric recall (official judge broken; corrected re-judge disclosed)",
         "Machine: MacBook Pro · M5 Pro · web research task",
         "Measured cost: $0.1989 (+ $0.1073 re-judge) · Max attempts per subtask: 2 · Scenario score = rubric recall"],
        [("4 / 10", "corrected score — working judge"), ("0", "official record — judge never ran"),
         ("2 / 2", "artifacts delivered (10/10 each)")],
        "An evidence-gathering task on how generative AI should evolve — dialogue (Chat) or autonomous action (Agent) — in the same layout as the paper's Figure 3, filled with this run's real artifacts. There are no eval screenshots in this scenario: the deliverables are two JSON research files.",
        strip, "grid-template-columns: repeat(2, 1fr);",
        fb, cards, tree, comp,
        "the run's own cached artifacts (meta_eval.json, both produced JSON files, the re-judge results)", stats='<div class="panel"><h2>Run stats</h2>\n<p class="note"><b>Duration:</b> 5m 52s (wall clock, launch to final scores) · <b>Measured cost:</b> $0.1989 (OpenRouter balance delta) + $0.1073 for the rubric re-judge · <b>Tokens:</b> 259,021 contestant tokens — input 246,539 (of which 162,915 cached) + output 12,482 across 20 model calls (agent run only). Contestant tokens are summed from the bridge session log (per-call usage, duplicate log records removed). The judges\' token usage is not recorded by the harness; their cost is included in the measured cost.</p></div>\n')
    (cache / "report.html").write_text(out)
    print("RES4 WROTE", len(out), "bytes")

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("code2", "all"):
        build_code2()
    if which in ("backend", "all"):
        build_backend()
    if which in ("code6", "all"):
        build_code6()
    if which == "mcp2":
        build_mcp2()
    if which == "res4":
        build_res4()
