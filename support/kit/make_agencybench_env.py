#!/usr/bin/env python3
"""Generate a real AgencyBench-v2 .env that points the benchmark's own
harness (SII Agent SDK) at Muse Wonder on the Meta Model API.

Usage:
  python make_agencybench_env.py <path-to-AgencyBench-v2/Game/scenario4>
Reads the Meta API key from the META_API_KEY environment variable if set;
otherwise writes a placeholder you fill in locally. The key is never
printed.
"""
import os
import sys
from pathlib import Path

TPL = """CONDA_ENV_NAME=agencybench
SANDBOX_BASE_URL=http://localhost:8080
SII_USERNAME=demo
SII_PASSWORD=demo
MAX_SUBTASK_ATTEMPTS=1
BRIDGE_TIMEOUT_MS=180000
SANDBOX_TIMEOUT_SEC=20

SII_AGENT_API_KEY={key}
SII_AGENT_API_BASE_URL=https://api.meta.ai/v1
SII_TARGET_MODEL=muse-wonder-1.0
SII_SYSTEM_PROMPT='You are a helpful assistant.'
SII_MAX_TURNS=25

EVAL_TEXT_API_KEY={key}
EVAL_TEXT_API_BASE_URL=https://api.meta.ai/v1
EVAL_TEXT_MODEL=muse-wonder-1.0

EVAL_VISION_PROVIDER=google
VISION_MODEL=your_vision_eval_model_name
GOOGLE_API_KEY=your_google_api_key_here
"""

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    target = Path(sys.argv[1])
    if not target.is_dir():
        sys.exit(f"scenario folder not found: {target}")
    key = os.environ.get("META_API_KEY", "") or os.environ.get("MODEL_API_KEY", "PUT_YOUR_META_MODEL_API_KEY_HERE")
    out = target / ".env.demo-muse"
    out.write_text(TPL.format(key=key), encoding="utf-8")
    print(f"wrote {out}  (review it, then: copy it over .env in that folder, "
          f"start the Docker sandbox, and run: python eval_task.py --visualize)")

if __name__ == "__main__":
    main()
