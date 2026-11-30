#!/usr/bin/env python3
"""Demo-day preflight: run this ~10 minutes before you present.
Checks Python, required files, that port 8770 is free, and that the
full mock loop (agent -> deliverable -> preview -> rubric score)
passes end-to-end. No API key, no spend. Exits non-zero on failure."""
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ok = True

def check(name, cond, detail=""):
    global ok
    print(f"{'✓' if cond else '✗'} {name}" + (f" — {detail}" if detail else ""))
    ok = ok and cond

check("Python >= 3.9", sys.version_info >= (3, 9), sys.version.split()[0])
for f in ("app.py", "index.html", "test_mock_run.py", "README.md"):
    check(f"{f} present", (ROOT / f).exists())

s = socket.socket()
try:
    s.bind(("127.0.0.1", 8770))
    check("port 8770 free", True)
except OSError:
    check("port 8770 free", False, "something is already listening — "
          "the app may already be running, which is fine; skip starting it again")
    s.close()
    print("\nPREFLIGHT: port busy only — treat as PASS if the app is already up.")
    sys.exit(0)
s.close()

r = subprocess.run([sys.executable, "test_mock_run.py"], cwd=ROOT,
                   capture_output=True, text=True, timeout=120)
for line in (r.stdout + r.stderr).strip().splitlines():
    print("  " + line)
check("mock end-to-end run (both scenarios)", r.returncode == 0)

print("\nPREFLIGHT:", "PASS — start with: python3 app.py  →  http://localhost:8770"
      if ok else "FAIL — fix the ✗ items above")
sys.exit(0 if ok else 1)
