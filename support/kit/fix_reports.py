"""Surgical fixes to the two built reports (2026-11-28):
- remove the Windows/Mac cross-run comparison block (user order)
- replace run-2 Gomoku narrative statics that leaked into both files
- correct measured costs ($1.41 certified Gomoku, $1.25 Frontend)
Asserts every replacement lands; verifies no stale strings remain.
"""
import re
from pathlib import Path

KIT = Path.home() / "workspace/agencybench-live-demo"
CMP_RE = re.compile(
    r'<h2 style="margin-top:18px">Three runs of the same scenario — what actually varies</h2>\s*'
    r'<table class="cmp">.*?</table><p class="note">Cell = final attempt.*?</p>',
    re.DOTALL,
)
FEEDBACK_OLD = (
    '<p class="note" style="margin-top:8px">Subtask 2 is the extreme case: attempt 1 never produced a '
    "deliverable (the harness failed to parse the agent's JSON plan), and attempt 2 — built on the returned "
    "feedback — scored a clean 10/10. Subtask 4's vision zeros are sandbox screenshot-capture timeouts, "
    "not judged quality (see its card).</p>"
)
ZERO_PATCH_OLD = (
    "<li>Zero platform patches were needed on macOS (the two transport-layer fixes of the Windows run — "
    "UTF-8 console env and the bridge <code>pathToFileURL</code> patch — are Windows-only). The harness file "
    "is content-identical to the Windows run's copy; only line endings differ (LF here, CRLF in the "
    "Windows checkout).</li>"
)
INFRA_OLD = (
    "<li><b>Infrastructure failures are marked, not hidden.</b> Attempts with an amber badge had a judge "
    "score of 0 because the sandbox timed out capturing screenshots or the harness failed to parse the "
    "agent's plan — the deliverable was never actually judged on that axis. Subtask 4's FAIL is entirely "
    "of this kind: its text judge scored 9/10 on both attempts.</li>"
)


def apply(path, pairs, label):
    t = path.read_text()
    for old, new in pairs:
        assert old in t, f"{label}: NOT FOUND: {old[:70]}"
        t = t.replace(old, new)
    path.write_text(t)
    print(f"{label}: {len(pairs)} replacements applied")


# ---------- Certified Gomoku report ----------
g = KIT / "official-run-mac-certified-2026-11-28/report.html"
t = g.read_text()
t2, n = CMP_RE.subn("", t)
assert n == 1, "gomoku: comparison block not removed"
g.write_text(t2)
apply(g, [
    ("$1.30", "$1.41"),
    (FEEDBACK_OLD,
     '<p class="note" style="margin-top:8px">Subtask 3 is this run\'s feedback showcase: attempt 1 scored '
     "9/4, and attempt 2 — built on the judges' returned feedback — scored a clean 10/10. No infrastructure "
     "failure occurred anywhere in this run; every attempt was captured and judged on its merits.</p>"),
    (ZERO_PATCH_OLD,
     "<li><b>Infrastructure patches (fully disclosed in PATCHES.md).</b> Three infrastructure-only fixes "
     "were active in this run: the plan extractor scans all JSON blocks for the first with a non-empty "
     "'files' list (the authors' version took the first block and discarded valid plans); the SDK bridge "
     "reader's line limit was raised from 64KB to 64MB (one oversized bridge event killed the previous "
     "run); plus the two temperature lines above. No prompts, rubrics, or scoring logic were touched. The "
     "two Windows transport fixes (UTF-8 console env, bridge pathToFileURL) are Windows-only and do not "
     "apply here.</li>"),
    (INFRA_OLD,
     "<li><b>Zero infrastructure incidents in this run.</b> Full-log tally: 0 screenshot-capture timeouts, "
     "0 plan-parse failures, 0 bridge errors, 0 tracebacks; all 7 attempts captured their eval screenshots. "
     "The one failed subtask (S1) is a genuine judging split — text 4 vs vision 10 on its final attempt — "
     "not an infrastructure artifact.</li>"),
], "gomoku-certified")

# ---------- Frontend report ----------
f = KIT / "official-run-frontend1-2026-11-28/report.html"
t = f.read_text()
t2, n = CMP_RE.subn("", t)
assert n == 1, "frontend: comparison block not removed"
f.write_text(t2)
apply(f, [
    ("<title>AgencyBench Official Run — Gomoku · Temperature-Locked Reproduction (Mac, Nov 28 2026)</title>",
     "<title>AgencyBench Official Run — Frontend scenario1 · Interactive USA Map (Mac, Nov 28 2026)</title>"),
    ('<p class="sub">Game · scenario1 — Gomoku (the paper\'s Fig. 3 example scenario) · Reproduction run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026</p>',
     '<p class="sub">Frontend · scenario1 — Interactive USA Map · Run on MacBook Pro (M5 Pro, macOS) — Nov 28, 2026</p>'),
    ('<p class="note">Five sequential tasks build one Gomoku game; each column is one subtask with its final '
     "attempt's eval screenshot and both judges' final scores — the same layout as the paper's Figure 3, "
     "filled with this run's real artifacts.</p>",
     '<p class="note">Five sequential tasks build one interactive USA map — responsive SVG map, state '
     "selection, pins and route playback with undo/redo, a persistence panel, and a diagnostics sidebar. "
     "Each column is one subtask with its final attempt's eval screenshot and both judges' final scores, "
     "in the layout style of the paper's Figure 3, filled with this run's real artifacts.</p>"),
    ("$1.30", "$1.25"),
    (FEEDBACK_OLD,
     '<p class="note" style="margin-top:8px">All five subtasks passed on their first attempt in this run — '
     "the feedback round was never needed.</p>"),
    (ZERO_PATCH_OLD,
     "<li>Same harness generation as the Game scenario, prepared identically: the two temperature lines, "
     "the plan-extractor patch, and the SDK reader-limit patch were all applied (see PATCHES.md). Zero "
     "infrastructure incidents occurred in this run.</li>"),
    (INFRA_OLD,
     "<li><b>No infrastructure failures in this run.</b> All five attempts were captured and judged on "
     "their merits; there are no amber-badged attempts in this report.</li>"),
    ("hardcoded at eval_task.py line 1818", "hardcoded in the authors' eval_task.py"),
], "frontend")

# ---------- Verify ----------
for p, bad in [
    (g, ["$1.30", "extreme case", 'class="cmp"', "Zero platform patches", "Three runs of the same scenario"]),
    (f, ["$1.30", "extreme case", 'class="cmp"', "Gomoku", "Zero platform patches", "Three runs of the same scenario"]),
]:
    txt = p.read_text()
    for b in bad:
        assert b not in txt, f"{p.name}: stale string remains: {b}"
    assert "</html>" in txt
    print(p.name, "verified clean,", len(txt), "bytes")
print("REPORT FIXES DONE")
