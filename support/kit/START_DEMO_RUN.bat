@echo off
REM ============================================================
REM  AGENCYBENCH LIVE DEMO - one-click tour run (Windows)
REM  Double-click this right after the title page, when you
REM  introduce Muse as co-author. Then present as usual.
REM  At the end, the results folder opens by itself.
REM  Key route: OpenRouter (OPENROUTER_API_KEY) preferred;
REM  a Meta Model API key (META_API_KEY) also works.
REM ============================================================
cd /d %~dp0
set "PYTHONUTF8=1"
title AgencyBench Tour Run - LIVE

if "%OPENROUTER_API_KEY%"=="" (
  echo Paste your OpenRouter API key (input is hidden), then Enter:
  echo ...or just press Enter to use a Meta key instead / run mock:
  for /f "delims=" %%K in ('powershell -NoProfile -Command "$s = Read-Host -AsSecureString; [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))"') do set "OPENROUTER_API_KEY=%%K"
)
if not "%OPENROUTER_API_KEY%"=="" goto real
if "%META_API_KEY%"=="" (
  echo Paste your Meta Model API key (input is hidden), then Enter:
  for /f "delims=" %%K in ('powershell -NoProfile -Command "$s = Read-Host -AsSecureString; [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))"') do set "META_API_KEY=%%K"
)
if "%META_API_KEY%"=="" (
  echo No key entered - starting in MOCK mode instead (offline stand-in, $0).
  python tour_run.py --mock
  goto done
)

:real
set "BENCH=%USERPROFILE%\AgencyBench\AgencyBench-v2"
if not exist "%BENCH%" set "BENCH=%USERPROFILE%\AgencyBench"
echo Starting the REAL tour run: Game/scenario1 (Gomoku), model muse-spark-1.3, budget cap $4.50
python tour_run.py --bench "%BENCH%"

:done
echo.
echo ================= RUN FINISHED =================
echo Full trace : results_tour\Game\scenario1\rollout.jsonl
echo Scores     : results_tour\Game\scenario1\meta_eval.json
echo Map        : results_tour\Game\scenario1\TOUR.md
start "" "%~dp0results_tour\Game\scenario1"
start "" "%~dp0results_tour\Game\scenario1\TOUR.md"
pause
