#!/bin/bash
# Bring up the free Docker runtime (Colima) + the AgencyBench sandbox
# on the Mac. Idempotent — safe to run after every reboot.
export PATH="$HOME/bin:$HOME/.local/bin:$PATH"
colima status >/dev/null 2>&1 || colima start --vm-type vz --cpu 4 --memory 8 --disk 40
if docker ps --format '{{.Names}}' | grep -qx agencybench-sandbox; then
  echo "sandbox already running"
elif docker ps -a --format '{{.Names}}' | grep -qx agencybench-sandbox; then
  docker start agencybench-sandbox
else
  docker run -d --name agencybench-sandbox --security-opt seccomp=unconfined \
    -p 8080:8080 ghcr.io/agent-infra/sandbox:latest
fi
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/ || true)
  [ "$code" = "200" ] && { echo "SANDBOX UP: http://localhost:8080 (HTTP 200)"; exit 0; }
  sleep 2
done
echo "sandbox did not come up — check: docker logs agencybench-sandbox"
exit 1
