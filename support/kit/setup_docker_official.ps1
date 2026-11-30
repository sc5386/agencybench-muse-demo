$log = "C:\Users\csccs\official_setup.log"
function L($m) { "$(Get-Date -Format HH:mm:ss) $m" | Out-File -Append -Encoding utf8 $log }
L "setup started"
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
  docker version --format "{{.Server.Version}}" 2>$null | Out-File -Append -Encoding utf8 $log
  if ($LASTEXITCODE -eq 0) { $ok = $true; L "engine up"; break }
  Start-Sleep 5
}
if (-not $ok) { L "ENGINE NEVER CAME UP"; exit 1 }
L "pulling sandbox image (12GB, be patient)"
docker pull ghcr.io/agent-infra/sandbox:latest 2>&1 | Select-Object -Last 3 | Out-File -Append -Encoding utf8 $log
L "pull done rc=$LASTEXITCODE"
docker rm -f agencybench-sandbox 2>$null | Out-Null
docker run -d --name agencybench-sandbox --security-opt seccomp=unconfined -p 8080:8080 ghcr.io/agent-infra/sandbox:latest 2>&1 | Out-File -Append -Encoding utf8 $log
L "container started rc=$LASTEXITCODE"
for ($i = 0; $i -lt 24; $i++) {
  try {
    $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 http://localhost:8080
    L "sandbox http $($r.StatusCode)"
    break
  } catch { Start-Sleep 5 }
}
L "setup finished"
