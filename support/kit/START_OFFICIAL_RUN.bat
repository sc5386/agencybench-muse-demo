@echo off
REM AgencyBench OFFICIAL harness live run - demo day launcher (proven path, Nov 26 2026)
REM 1) sandbox container up  2) trigger scheduled task ABEval (run_eval.bat)  3) show log
docker start agencybench-sandbox 2>nul
docker ps --filter name=agencybench-sandbox --format "{{.Names}} {{.Status}}"
schtasks /run /tn ABEval
echo.
echo Run launched. Progress: C:\Users\csccs\official_run.log
echo Run folder: C:\Users\csccs\AgencyBench-official\AgencyBench-v2\Game\scenario1\muse-spark-1.3
pause
