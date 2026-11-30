@echo off
REM One-shot finisher for the FIRST Docker setup on this Windows desktop.
REM Run AFTER the reboot that enables the hypervisor (HCS_E_HYPERV_NOT_INSTALLED fix).
REM   1) starts the Docker service and Docker Desktop
REM   2) waits for the engine (first boot can take several minutes)
REM   3) pulls the AgencyBench sandbox image (~12 GB, first time only)
REM   4) hands off to start_docker.bat to run the container + health check
REM After this succeeds once, day-to-day bring-up is just start_docker.bat.
setlocal
set DOCKER=%ProgramFiles%\Docker\Docker\resources\bin\docker.exe
if not exist "%DOCKER%" set DOCKER=docker

net start com.docker.service >nul 2>&1

"%DOCKER%" version >nul 2>&1
if not errorlevel 1 goto engine_up
start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
echo Waiting for the Docker engine (first start can take a few minutes)...
for /L %%i in (1,1,90) do (
  timeout /t 5 /nobreak >nul 2>&1
  "%DOCKER%" version >nul 2>&1 && goto engine_up
)
echo Docker engine did not start. If Docker Desktop shows an error, note it down.
exit /b 1

:engine_up
echo Engine is up:
"%DOCKER%" version --format "server {{.Server.Version}}"
echo Pulling the AgencyBench sandbox image (first run only, ~12 GB)...
"%DOCKER%" pull ghcr.io/agent-infra/sandbox:latest
if errorlevel 1 (
  echo Image pull failed - check the network connection and run this file again.
  exit /b 1
)
call "%~dp0start_docker.bat"
