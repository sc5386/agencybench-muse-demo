@echo off
REM Open the finished tour-run artifacts (trace, scores, screenshots, map).
cd /d %~dp0
start "" "%~dp0results_tour\Game\scenario1"
start "" "%~dp0results_tour\Game\scenario1\TOUR.md"
