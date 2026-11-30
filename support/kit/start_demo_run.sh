#!/bin/bash
# ============================================================
#  AGENCYBENCH LIVE DEMO - one-click tour run (Mac)
#  Run this right after the title page, when you introduce
#  Muse as co-author:   bash start_demo_run.sh
#  Then present as usual. At the end, TOUR.md opens by itself.
#  Key route: OpenRouter (OPENROUTER_API_KEY) preferred;
#  a Meta Model API key (META_API_KEY) also works.
# ============================================================
cd "$(dirname "$0")"
export PATH="$HOME/bin:$HOME/.local/bin:$PATH"

# Bring the Docker sandbox up if it is not running (safe to skip if already up)
if ! curl -s -o /dev/null http://localhost:8080; then
  echo "Starting Docker sandbox (Colima)..."
  colima start >/dev/null 2>&1
  docker start agencybench-sandbox >/dev/null 2>&1
fi

if [ -z "$OPENROUTER_API_KEY" ]; then
  read -s -p "Paste your OpenRouter API key (hidden), then Enter - or just Enter for a Meta key / mock: " OPENROUTER_API_KEY
  echo
  export OPENROUTER_API_KEY
fi

if [ -z "$OPENROUTER_API_KEY" ] && [ -z "$META_API_KEY" ]; then
  read -s -p "Paste your Meta Model API key (hidden), then Enter: " META_API_KEY
  echo
  export META_API_KEY
fi

if [ -z "$OPENROUTER_API_KEY" ] && [ -z "$META_API_KEY" ]; then
  echo "No key entered - starting in MOCK mode instead (offline stand-in, \$0)."
  python3 tour_run.py --mock
else
  echo "Starting the REAL tour run: Game/scenario1 (Gomoku), model muse-spark-1.3, budget cap \$4.50"
  python3 tour_run.py
fi

echo
echo "================= RUN FINISHED ================="
echo "Full trace : results_tour/Game/scenario1/rollout.jsonl"
echo "Scores     : results_tour/Game/scenario1/meta_eval.json"
echo "Map        : results_tour/Game/scenario1/TOUR.md"
open results_tour/Game/scenario1/TOUR.md 2>/dev/null
open results_tour/Game/scenario1 2>/dev/null
