#!/bin/bash
# $5-class augmentation runs. Hard cap enforced inside full_bench.py
# (agent + judge tokens at Wonder list prices, checked every turn).
# Usage:  ./run_budget.sh deep      — one full scenario (Game/scenario4, 5 subtasks)
#         ./run_budget.sh breadth   — subtask 1 only, all 32 scenarios
# Prereq: export META_API_KEY=<your key from dev.meta.ai>  (env only, never saved)
set -e
cd "$(dirname "$0")"
if [ -z "$META_API_KEY" ]; then
  echo "META_API_KEY is not set in this terminal. Run: export META_API_KEY=... first."
  exit 1
fi
MODE="${1:-deep}"
MODEL="${MODEL:-muse-wonder-1.0}"   # e.g. MODEL=muse-spark-1.3 ./run_budget.sh deep
echo "Model: $MODEL"
if [ "$MODE" = "deep" ]; then
  caffeinate -dimsu python3 full_bench.py --bench "$HOME/AgencyBench/AgencyBench-v2" \
    --out results --only Game/scenario4 --model "$MODEL" --budget-usd 4.50 --max-turns 20 --max-attempts 2 2>&1 | tee -a budget_run.log
elif [ "$MODE" = "breadth" ]; then
  caffeinate -dimsu python3 full_bench.py --bench "$HOME/AgencyBench/AgencyBench-v2" \
    --out results --first-only --model "$MODEL" --budget-usd 4.50 --max-turns 12 --max-attempts 1 2>&1 | tee -a budget_run.log
else
  echo "usage: ./run_budget.sh deep|breadth"; exit 1
fi
python3 aggregate.py results
echo "Done — see AUGMENTED_TABLE.md"
