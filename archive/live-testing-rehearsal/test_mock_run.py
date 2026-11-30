#!/usr/bin/env python3
"""End-to-end smoke test: starts app.py, runs a MOCK run, asserts the
deliverable is built, preview serves, and the rubric score is computed.
No API key, no spend."""
import json
import subprocess
import sys
import time
import urllib.request

BASE = "http://127.0.0.1:8770"

def get(p):
    with urllib.request.urlopen(BASE + p, timeout=10) as r:
        return r.read().decode()

def post(p, obj):
    req = urllib.request.Request(BASE + p, data=json.dumps(obj).encode(),
                                 method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())

def main():
    srv = subprocess.Popen([sys.executable, "app.py"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        for _ in range(50):
            try:
                get("/api/scenarios"); break
            except Exception:
                time.sleep(0.2)
        for scenario, marker in (("tictactoe", "Tic-Tac-Toe"), ("gomoku", "Gomoku")):
            rid = post("/api/run", {"mock": True, "scenario": scenario})["run_id"]
            since, done, result = 0, False, None
            for _ in range(100):
                j = json.loads(get(f"/api/events/{rid}?since={since}"))
                since += len(j["events"]); done, result = j["done"], j["result"]
                if done: break
                time.sleep(0.3)
            assert done and result, f"{scenario}: run did not finish"
            assert result["score"] >= 8.0, f"{scenario}: mock score too low: {result}"
            html = get(f"/api/preview/{rid}/index.html")
            assert marker in html and "window.app" in html, f"{scenario}: preview bad"
            kinds = [c["rubric"] for c in result["checks"]]
            print(f"PASS  {scenario}: score={result['score']}/10  rubrics={len(kinds)}  preview OK")
    finally:
        srv.terminate()

if __name__ == "__main__":
    main()
