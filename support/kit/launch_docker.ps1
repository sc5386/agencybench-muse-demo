$action = New-ScheduledTaskAction -Execute "C:\Program Files\Docker\Docker\Docker Desktop.exe"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1)
$principal = New-ScheduledTaskPrincipal -UserId "csccs" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName "DockerLaunch" -Action $action -Trigger $trigger -Principal $principal -Force | Out-Null
Start-ScheduledTask -TaskName "DockerLaunch"
"LAUNCHED $(Get-Date -Format HH:mm:ss)" | Out-File C:\Users\csccs\docker_launch.txt
