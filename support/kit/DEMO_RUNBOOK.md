# Live demo runbook — AgencyBench × Muse Wonder (~3 minutes)

## Before you present (10 min ahead)
1. On the Mac: `cd ~/agencybench-live-demo-test && python3 preflight.py`
   — expect `PREFLIGHT: PASS`. It re-runs the whole mock loop, both scenarios.
2. `python3 app.py`, open <http://localhost:8770>, leave the tab open.
3. Have your Meta Model API key ready to paste (dev.meta.ai dashboard).
   It lives only in the app's memory for the run — say that out loud if
   anyone asks where the key goes.

## Talk track
**Hook (30s).** "AgencyBench — arXiv:2601.11044 — measures agents on
real-world tasks averaging a million tokens and ~90 tool calls. Its most
interesting finding isn't the leaderboard: it's §4.7 — the *same model*
scores differently in different harnesses. Claude Opus gained +20.5 points
in its native scaffold. So: is an agent the model, or the model plus its
harness? Let's run that experiment live, in miniature."

**Live run (90s).** Pick **Gomoku · Task 1**, max turns 25, paste the key,
Run. Narrate the stream: "This is not my Muse — no memory of me, no
connectors. It's Muse Wonder the raw model, `muse-wonder-1.0` on the Meta
Model API, dropped into an AgencyBench-style scaffold: an isolated
workspace, five tools, and a rubric waiting at the end." Point at each
tool call as it lands. When the board renders: "Fifteen by fifteen, 225
intersections — built from one paragraph of spec."

**Score (30s).** "And here's the benchmark part: no human judging. The
rubric checks the deliverable — board geometry, labels, alternating
stones, the `window.app` test hooks — and writes `meta_eval.json`, the
same output format as the real benchmark. A full scenario would chain
five tasks like this — win detection, replay, persistence, diagnostics —
for hours. We ran task 1 of 5, live."

**Close (15s).** "Same model, different harness, measurably different
agent. The scaffold is part of the intelligence."

## If anything goes wrong live
- **Network / API error in the log:** tick **Mock mode**, Run again. The
  full loop — tools, deliverable, preview, 10/10 rubric — rehearses
  offline for $0. Say: "Venue network — here's the identical loop with a
  stand-in model; the harness doesn't care which model is behind the API,
  which is rather the point."
- **Model stalls or rambles:** max turns caps it at 25; the rubric scores
  whatever exists. A partial score is still a demo — the benchmark's best
  model only averages 56.5%.
- **Port busy:** the app is already running; just open the tab.

## Numbers to have in your head
- Full AgencyBench scenario: ~1M tokens, ~90 tool calls, 0.3–1.4 h.
- This cut: 1 subtask, ≤25 turns — minutes, small fraction of the cost.
- Muse Wonder API: $4 / $20 per million input / output tokens.
- Paper headline: proprietary models 48.4% vs open-source 32.1% average;
  best single score GPT-5.2 at 56.5%.
