#!/bin/bash
# Run the full AgencyBench x Muse Wonder augmentation on the Mac.
# Prereq (once, in this terminal):  export META_API_KEY=<your key from dev.meta.ai>
# The key is read from the environment only; it is never written to disk.
set -e
cd "$(dirname "$0")"
if [ -z "$META_API_KEY" ]; then
  echo "META_API_KEY is not set in this terminal. Run: export META_API_KEY=... first."
  exit 1
fi
# Keep the Mac awake for the whole run (runs are resumable if interrupted).
caffeinate -dimsu python3 full_bench.py --bench "$HOME/AgencyBench/AgencyBench-v2" --out results 2>&1 | tee -a full_bench.log
python3 aggregate.py results
echo "Done — see AUGMENTED_TABLE.md"
