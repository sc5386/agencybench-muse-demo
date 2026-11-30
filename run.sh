#!/bin/bash
# AgencyBench Gomoku demo - one line:
#   bash ~/AgencyBenchDemo/run.sh           preflight + run the official Gomoku eval (paid, ~$1.4)
#   bash ~/AgencyBenchDemo/run.sh --check   preflight only (free, no launch)
# After the run, the output folder gets the FULL Fig. 3-style report as
# report.html (the quick summary is kept as summary.html).
set -uo pipefail
DEMO="$HOME/AgencyBenchDemo"
KIT="$DEMO/support/kit"
SCEN="$HOME/AgencyBench/AgencyBench-v2/Game/scenario1"
if [ "${1:-}" = "--check" ]; then exec bash "$KIT/run_demo_mac.sh" --check; fi

usage_now() {
  python3 - "$SCEN/.env" << "PYEOF" 2>/dev/null || echo ""
import json, sys, urllib.request
kv = {}
for line in open(sys.argv[1]):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip()
key = kv.get("SII_AGENT_API_KEY", "")
if not key:
    sys.exit(1)
req = urllib.request.Request("https://openrouter.ai/api/v1/credits",
                             headers={"Authorization": "Bearer " + key})
print(json.load(urllib.request.urlopen(req, timeout=20))["data"]["total_usage"])
PYEOF
}

TS="$(date +%Y%m%d-%H%M%S)"
OUT="$DEMO/results/run-$TS"
mkdir -p "$OUT"
U0="$(usage_now)"
T0=$(date +%s)
bash "$KIT/run_demo_mac.sh"
RC=$?
T1=$(date +%s)
DUR=$(printf "%dm %02ds" $(( (T1 - T0) / 60 )) $(( (T1 - T0) % 60 )))
U1="$(usage_now)"
COST=""
if [ -n "$U0" ] && [ -n "$U1" ]; then
  COST="$(python3 -c "print('\$%.2f' % (float('$U1') - float('$U0')))" 2>/dev/null || echo "")"
fi
cp "$HOME/official_run_demo.log" "$OUT/run.log" 2>/dev/null || true
if [ -f "$SCEN/muse-spark-1.3/meta_eval.json" ]; then
  python3 "$DEMO/support/package_run.py" "$SCEN/muse-spark-1.3" "$OUT" || true
  if python3 "$DEMO/support/build_full_report.py" "$SCEN/muse-spark-1.3" "$OUT/report-full.html" "$COST" "$(date '+%b %d, %Y')" "$DUR"; then
    [ -f "$OUT/report.html" ] && mv "$OUT/report.html" "$OUT/summary.html"
    mv "$OUT/report-full.html" "$OUT/report.html"
    echo "Full report: $OUT/report.html (quick summary kept as summary.html)"
  else
    echo "WARNING: full report build failed - the quick summary remains report.html; raw data is complete in raw/"
  fi
fi
echo "=================================================="
echo "OUTPUT FOLDER: $OUT"
echo "  report.html    - FULL Fig. 3-style report (open this)"
echo "  summary.html   - quick summary (scores, judge notes, screenshots)"
echo "  meta_eval.json - raw official scores"
echo "  play/index.html - the finished Gomoku game (double-click to play)"
echo "  raw/           - the complete raw run folder"
echo "  run.log        - full terminal log"
exit $RC
