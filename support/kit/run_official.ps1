$env:PATH = "C:\Users\csccs\node-v20.19.0-win-x64;" + $env:PATH
Set-Location C:\Users\csccs\AgencyBench-official\AgencyBench-v2\Game\scenario1
& C:\Users\csccs\AgencyBench-official\.venv\Scripts\python.exe eval_task.py *> C:\Users\csccs\official_run.log
