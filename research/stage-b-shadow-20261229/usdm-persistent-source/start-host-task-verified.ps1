$ErrorActionPreference='Stop'
$Name='DF-FR-USDM-Research-Host-R1'
$Identity=[System.Security.Principal.WindowsIdentity]::GetCurrent()
$WSL='C:\Windows\System32\wsl.exe'
$Args='-d NorthStarUbuntu -- /bin/sh /home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/foreground-host.sh'
$Task=Get-ScheduledTask -TaskName $Name
# Task Scheduler normalizes the local principal from DOMAIN\name to name.
# Verify both stored account representations resolve to the exact current SID.
function CurrentSidMatch([string]$Account) {
 if($Account -notmatch '\\'){$Account="$env:COMPUTERNAME\$Account"}
 $Sid=(New-Object System.Security.Principal.NTAccount($Account)).Translate([System.Security.Principal.SecurityIdentifier])
 return $Sid.Value -eq $Identity.User.Value
}
if ([string]$Task.State -ne 'Ready' -or $Task.Actions.Count -ne 1 -or $Task.Actions[0].Execute -ne $WSL -or $Task.Actions[0].Arguments -ne $Args -or -not (CurrentSidMatch $Task.Principal.UserId) -or [string]$Task.Principal.LogonType -ne 'Interactive' -or [string]$Task.Principal.RunLevel -ne 'Limited' -or [string]$Task.Settings.MultipleInstances -ne 'IgnoreNew' -or $Task.Settings.ExecutionTimeLimit -ne 'PT0S' -or $Task.Settings.RestartCount -ne 0 -or $Task.Triggers.Count -ne 1 -or $Task.Triggers[0].CimClass.CimClassName -ne 'MSFT_TaskLogonTrigger' -or -not (CurrentSidMatch $Task.Triggers[0].UserId)) { throw 'TASK_CONFIGURATION_MISMATCH_DO_NOT_START' }
Start-ScheduledTask -TaskName $Name
Start-Sleep -Seconds 3
$Task=Get-ScheduledTask -TaskName $Name
$Info=Get-ScheduledTaskInfo -TaskName $Name
[ordered]@{task_name=$Name;state=[string]$Task.State;last_task_result=$Info.LastTaskResult;principal_current_identity_match=(CurrentSidMatch $Task.Principal.UserId);interactive=([string]$Task.Principal.LogonType -eq 'Interactive');limited=([string]$Task.Principal.RunLevel -eq 'Limited');single_trigger=($Task.Triggers.Count -eq 1);atlogon_current_identity_match=(CurrentSidMatch $Task.Triggers[0].UserId);ignore_new=([string]$Task.Settings.MultipleInstances -eq 'IgnoreNew');execution_time_limit=$Task.Settings.ExecutionTimeLimit;restart_count=$Task.Settings.RestartCount;exact_action=($Task.Actions[0].Execute -eq $WSL -and $Task.Actions[0].Arguments -eq $Args);raw_market_values_output=0;economic_values_output=0;real_orders=0} | ConvertTo-Json -Compress

