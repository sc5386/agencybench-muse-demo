#!/bin/bash
# AgencyBench live demo - one-line launcher (Mac, demo day).
#   bash run_demo_mac.sh           preflight + launch the official Game/scenario1 eval
#   bash run_demo_mac.sh --check   preflight only (no launch, no cost)
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
SCEN="$HOME/AgencyBench/AgencyBench-v2/Game/scenario1"
export PATH="$HOME/bin:$HOME/node-v20.19.0-darwin-arm64/bin:$PATH"
echo "[1/4] sandbox: restarting container..."
docker restart agencybench-sandbox >/dev/null
code=""
for i in $(seq 1 30); do code=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/ || true); [ "$code" = "200" ] && break; sleep 2; done
[ "$code" = "200" ] || { echo "SANDBOX NOT HEALTHY (got ${code:-none})"; exit 1; }
echo "    sandbox HTTP 200 OK"
echo "[2/4] .env key slots (length check only)..."
python3 - "$SCEN/.env" << "PYEOF"
import sys
kv = {}
for line in open(sys.argv[1]):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip()
for slot in ("SII_AGENT_API_KEY", "EVAL_TEXT_API_KEY", "QWEN_VISION_API_KEY"):
    n = len(kv.get(slot, ""))
    print("    %s: len %d" % (slot, n))
    assert n >= 50, slot + " EMPTY OR PLACEHOLDER"
print("    keys OK")
PYEOF
echo "[3/4] SDK bridge reader-limit patch..."
grep -rlq "limit=67108864" "$HOME/AgencyBench/.venv/lib" || { echo "SDK PATCH MISSING - run: python3 $KIT/apply_infra_patches.py"; exit 1; }
echo "    patch present OK"
if [ "${1:-}" = "--check" ]; then echo "[4/4] --check passed. Launch with: bash $KIT/run_demo_mac.sh"; exit 0; fi
echo "[4/4] launching official eval (Game/scenario1, Muse Spark 1.3)..."
cd "$SCEN"
"$HOME/AgencyBench/.venv/bin/python" eval_task.py 2>&1 | tee "$HOME/official_run_demo.log"
echo "DONE. Results: $SCEN/muse-spark-1.3/meta_eval.json"
