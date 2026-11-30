# Demo day cheat sheet — AgencyBench OFFICIAL harness live run (Nov 30, 2026)

**This file was rewritten Nov 27.** The old version described the retired
reimplementation (`tour_run.py`, Meta-key prompt, mock mode, $4.50 cap).
That flow is dead — do not use `START_DEMO_RUN.bat` / `start_demo_run.sh` on demo day.
Everything below is the path proven by the successful official run of Nov 26, 2026
(Game/scenario1 Gomoku: 4/5 subtasks passed, ~17 min, exit 0).

## The flow (matches the deck)

1. **Title page** — introduce Muse as co-author.
2. **Immediately start the run** (it works backstage while you present):
   - At the desktop, double-click `START_OFFICIAL_RUN.bat` (in this kit; copy it to
     `C:\Users\csccs\agencybench-live-demo\` beforehand, or run it from here).
     It starts the sandbox container if needed, then triggers the scheduled task
     **ABEval** → `run_eval.bat` → the authors' `eval_task.py`.
   - Equivalent terminal command: `schtasks /run /tn ABEval`.
   - NEVER launch eval_task.py via Start-Process / a plain SSH session — the process
     dies silently within a minute. The scheduled task is the only reliable launcher.
3. **Present.** Slides §4 steps 1–4 narrate what the run is doing backstage.
   Timing from Nov 26: subtask 1 ≈ 6 min (two judged attempts), subtasks 2–5 ≈ 3 min
   each, ~17 min total. Peek at progress in `C:\Users\csccs\official_run.log`
   (`[EVAL][Text] score=` / `[EVAL][Vision] score=` lines).
4. **Reveal (at §10)** — the finished run lands in
   `C:\Users\csccs\AgencyBench-official\AgencyBench-v2\Game\scenario1\muse-spark-1.3\`
   with `meta_eval.json` at its root. Build the visual report:
   `python build_report.py <path-to-run-folder>` → `report.html` (same format as
   the Nov 26 report). Open the report + the run folder's screenshots/replay.webm.

## The night before (5 minutes, at the desktop)

1. Desktop on; Docker Desktop open and logged in (engine green). SVM Mode is already
   enabled in BIOS — do not touch BIOS settings.
2. `docker images` lists `ghcr.io/agent-infra/sandbox:latest` (pulled Nov 26 — do NOT
   re-pull; pulls only work from your own terminal anyway, never from SSH).
3. **Check the .env key slots are non-empty** —
   `C:\Users\csccs\AgencyBench-official\AgencyBench-v2\Game\scenario1\.env`:
   `SII_AGENT_API_KEY`, `EVAL_TEXT_API_KEY`, `QWEN_VISION_API_KEY` (same OpenRouter
   key in all three). Empty slots = a silent all-zero run; this actually happened
   on Nov 26 before the fix.
4. Balance check: $24.93 remained after Nov 26; one scenario run costs ~$1–2.

## If the live run hiccups — the fallback is already real

The Nov 26 run is genuine and presentable as-is:
- Report: `official-run-2026-11-26/report.html` (in this kit)
- Data: `official-run-2026-11-26/meta_eval.json`; full run folder on the desktop.
Present from the report and say it's Thursday night's run — it is the truth.

## Talking points (all verified Nov 26)

- Scores: S1 FAIL (text 4/8 → 4/10 — Sonnet's text score never moved), S2 PASS 10/10
  first try, S3 PASS on retry (4/4 → 7/6), S4 PASS on retry (4/4 → 8/6),
  S5 PASS 10/6 first try.
- Feedback effect: every retried subtask improved after rubric feedback — the
  paper's Table 3 pattern, reproduced in our own run.
- Judge disagreement on subtask 1 (vision 10 vs text 4) → bridges to the
  "judges are models too" slide.
- Q&A authenticity detail: the Chinese line atop every prompt in meta_eval.json is
  the authors' own workspace-confinement template (eval_task.py line 1818); the
  harness file that ran is byte-identical to the public repo (SHA-256 f167ec0b…).
- Deviations, stated plainly: text judge is Sonnet 4.5 (the paper's Sonnet 4 is
  delisted on OpenRouter); vision judge is paper-exact (Gemini 2.5 Pro); two
  transport-layer Windows fixes (UTF-8 console env; one-line `pathToFileURL` patch
  in the bridge launcher stub). No prompts, rubrics, or scoring logic touched.

## Landmines (learned Nov 26, the hard way)

- All-zero scores + 14-char "Task completed" responses = empty .env keys. Stop,
  fix the .env, relaunch — with keys present, degenerate attempts still bill
  input tokens, so catch it on subtask 1.
- `docker pull` from an SSH session always fails (credential helper is bound to
  your interactive logon session). Your terminal is the only pull path.
- The Mac route needs the lid OPEN the whole time (it sleeps shut and dies).
- Playwright browsers are installed (the ffmpeg-1011 crash is fixed); if a future
  update wipes them: `.venv\Scripts\python.exe -m playwright install chromium`.

## STANDING ORDER (user, 2026-11-28 evening) — everything lives and runs on the user's machines
- ALL code, Docker, and the demo kit are generated and run ONLY on the user's own machines (this Mac / the Windows desktop). Muse's VM runs NOTHING for this project — no report builds, no scripts, no staging.
- This kit's canonical home is THIS Mac: ~/workspace/agencybench-live-demo. The VM-side copy was removed after a hash-verified transfer (176 files).
- Demo-day launch is one line typed by the user in this Mac's terminal — no messages to Muse:
    bash ~/workspace/agencybench-live-demo/run_demo_mac.sh
  Preflight-only check (no cost): add --check. The script restarts the sandbox, verifies HTTP 200, checks the .env key slots by length, and verifies the SDK patch before launching.

## Front door (2026-11-29)
The demo kit now lives at ~/AgencyBenchDemo/support/kit (moved intact); the clean user-facing folder is ~/AgencyBenchDemo with a one-line launcher: bash ~/AgencyBenchDemo/run.sh (preflight + official Gomoku run, output packaged into ~/AgencyBenchDemo/results/run-<timestamp>/). Old paths (~/workspace/agencybench-live-demo, ~/AgencyBench-latest-reports) are symlinks and keep working.

## Full report wired into run.sh (2026-11-29)
bash ~/AgencyBenchDemo/run.sh now also measures the OpenRouter balance delta across the run and renders the FULL Fig. 3-style report (support/build_full_report.py - a parameterized fork of build_report_full.py whose narrative lines are all computed from the new run's own meta_eval.json; no comparison table, per the standing order) into results/run-<timestamp>/report.html, keeping the quick summary as summary.html. Verified zsh on the certified run folder: 908 KB, 4/5, 12 embedded screenshots, 29 code blocks, zero stale strings from earlier runs. If the report step fails, the summary and raw data remain intact.
