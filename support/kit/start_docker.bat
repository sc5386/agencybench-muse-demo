@echo off
REM Bring up Docker Desktop + the AgencyBench sandbox on Windows.
REM Idempotent - safe to run after every reboot. Mirrors start_docker.sh (Mac).
setlocal
set DOCKER=%ProgramFiles%\Docker\Docker\resources\bin\docker.exe
if not exist "%DOCKER%" set DOCKER=docker

net start com.docker.service >nul 2>&1

"%DOCKER%" version >nul 2>&1
if not errorlevel 1 goto engine_up
start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
echo Waiting for the Docker engine...
for /L %%i in (1,1,60) do (
  timeout /t 5 /nobreak >nul 2>&1
  "%DOCKER%" version >nul 2>&1 && goto engine_up
)
echo Docker engine did not start - open Docker Desktop and check its status.
exit /b 1

:engine_up
"%DOCKER%" ps --format "{{.Names}}" | findstr /x /c:"agencybench-sandbox" >nul 2>&1
if not errorlevel 1 (
  echo sandbox already running
  goto health
)
"%DOCKER%" ps -a --format "{{.Names}}" | findstr /x /c:"agencybench-sandbox" >nul 2>&1
if not errorlevel 1 (
  "%DOCKER%" start agencybench-sandbox
) else (
  "%DOCKER%" run -d --name agencybench-sandbox --security-opt seccomp=unconfined -p 8080:8080 ghcr.io/agent-infra/sandbox:latest
)

:health
for /L %%i in (1,1,30) do (
  powershell -NoProfile -Command "try { if ((Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 http://localhost:8080/).StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" && (
    echo SANDBOX UP: http://localhost:8080 (HTTP 200)
    exit /b 0
  )
  timeout /t 2 /nobreak >nul 2>&1
)
echo sandbox did not come up - check: docker logs agencybench-sandbox
exit /b 1
