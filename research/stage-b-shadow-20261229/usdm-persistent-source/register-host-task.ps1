$ErrorActionPreference='Stop'
$Name='DF-FR-USDM-Research-Host-R1'
$Identity=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$WSL='C:\Windows\System32\wsl.exe'
$Args='-d NorthStarUbuntu -- /bin/sh /home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/foreground-host.sh'
if (Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue) { throw 'TASK_ALREADY_EXISTS' }
if (-not (Test-Path -LiteralPath $WSL -PathType Leaf)){ throw 'WSL_PATH' }
$Action=New-ScheduledTaskAction -Execute $WSL -Argument $Args
$Trigger=New-ScheduledTaskTrigger -AtLogOn -User $Identity
$Principal=New-ScheduledTaskPrincipal -UserId $Identity -LogonType Interactive -RunLevel Limited
$Settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $Name -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings | Out-Null
$Task=Get-ScheduledTask -TaskName $Name
if ($Task.Actions.Count -ne 1 -or $Task.Actions[0].Execute -ne $WSL -or $Task.Actions[0].Arguments -ne $Args -or $Task.Principal.UserId -ne $Identity -or [string]$Task.Principal.LogonType -ne 'Interactive' -or [string]$Task.Principal.RunLevel -ne 'Limited' -or [string]$Task.Settings.MultipleInstances -ne 'IgnoreNew' -or $Task.Settings.ExecutionTimeLimit -ne 'PT0S' -or $Task.Settings.RestartCount -ne 0 -or $Task.Triggers.Count -ne 1 -or $Task.Triggers[0].UserId -ne $Identity) { throw 'TASK_CONFIGURATION_MISMATCH_DO_NOT_START' }
Start-ScheduledTask -TaskName $Name
Start-Sleep -Seconds 3
$Task=Get-ScheduledTask -TaskName $Name
$Info=Get-ScheduledTaskInfo -TaskName $Name
$Result=[ordered]@{task_name=$Name;state=[string]$Task.State;last_task_result=$Info.LastTaskResult;principal_current_identity_match=($Task.Principal.UserId -eq $Identity);interactive=([string]$Task.Principal.LogonType -eq 'Interactive');limited=([string]$Task.Principal.RunLevel -eq 'Limited');single_trigger=($Task.Triggers.Count -eq 1);atlogon_current_identity_match=($Task.Triggers[0].UserId -eq $Identity);ignore_new=([string]$Task.Settings.MultipleInstances -eq 'IgnoreNew');execution_time_limit=$Task.Settings.ExecutionTimeLimit;restart_count=$Task.Settings.RestartCount;exact_action=($Task.Actions[0].Execute -eq $WSL -and $Task.Actions[0].Arguments -eq $Args);raw_market_values_output=0;economic_values_output=0;real_orders=0}
$Result | ConvertTo-Json -Compress

