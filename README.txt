AgencyBench Gomoku demo - clean front door
============================================

RUN IT (one line, in Terminal):
  bash ~/AgencyBenchDemo/run.sh

Free preflight check (no run, no cost):
  bash ~/AgencyBenchDemo/run.sh --check

WHAT YOU GET - each run creates one folder:  results/run-YYYYMMDD-HHMMSS/
  report.html      the FULL Fig. 3-style report, same format as reports/ -
                   scores, embedded screenshots, judge notes, all code, file tree
  summary.html     a quick summary (scores, judge notes, screenshots)
  meta_eval.json   the raw official score file
  play/index.html  the finished Gomoku game - double-click to play
  screenshots/     every eval screenshot
  raw/             the complete raw run folder, untouched
  run.log          the full terminal log
  (If the full-report step ever fails, report.html stays the quick summary
   and the raw data is still complete - nothing is lost.)

FOLDERS HERE
  play/gomoku/         the certified Nov 28 Gomoku game (4/5 run), ready to play
  reports/             all six scenario reports (HTML) with their deliverables
  results/             certified-2026-11-28/ is the verified 4/5 fallback run;
                       new runs land next to it as run-<timestamp>/
  presentation/        the class deck PDF
  support/kit/         the original engineering kit, moved here intact
                       (builders, patches, archives, runbooks)
  support/package_run.py    builds the per-run output folder above
  support/build_full_report.py  renders the full report from a run folder
                       (all narrative computed from that run's own data)

Notes: the official harness code itself stays in ~/AgencyBench (its paths are
fixed by the authors). The old locations ~/workspace/agencybench-live-demo and
~/AgencyBench-latest-reports are symlinks to this folder, so nothing that
referenced them breaks.

archive/ - superseded material (Nov 28 Research run, the retired live-testing rehearsal kit, the old kit archive). Not demo material; kept only for the record.
