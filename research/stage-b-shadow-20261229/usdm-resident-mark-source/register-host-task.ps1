$ErrorActionPreference='Stop'
$Name='DF-FR-USDM-Mark-Research-Host-R1'
$Identity=[System.Security.Principal.WindowsIdentity]::GetCurrent()
$WSL='C:\Windows\System32\wsl.exe'
$Args='-d NorthStarUbuntu -- /bin/sh /home/northstarlab/df-fr-usdm-mark-field-service-20261229-private/foreground-host.sh'
if (Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue) { throw 'TASK_ALREADY_EXISTS' }
if (-not (Test-Path -LiteralPath $WSL -PathType Leaf)){ throw 'WSL_PATH' }
$Action=New-ScheduledTaskAction -Execute $WSL -Argument $Args
$Trigger=New-ScheduledTaskTrigger -AtLogOn -User $Identity.Name
$Principal=New-ScheduledTaskPrincipal -UserId $Identity.Name -LogonType Interactive -RunLevel Limited
$Settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $Name -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings | Out-Null
$Task=Get-ScheduledTask -TaskName $Name
# Task Scheduler normalizes the local principal from DOMAIN\name to name.
# Verify both stored account representations resolve to the exact current SID.
function CurrentSidMatch([string]$Account) {
 if($Account -notmatch '\\'){$Account="$env:COMPUTERNAME\$Account"}
 $Sid=(New-Object System.Security.Principal.NTAccount($Account)).Translate([System.Security.Principal.SecurityIdentifier])
 return $Sid.Value -eq $Identity.User.Value
}
if ([string]$Task.State -ne 'Ready' -or $Task.Actions.Count -ne 1 -or $Task.Actions[0].Execute -ne $WSL -or $Task.Actions[0].Arguments -ne $Args -or -not (CurrentSidMatch $Task.Principal.UserId) -or [string]$Task.Principal.LogonType -ne 'Interactive' -or [string]$Task.Principal.RunLevel -ne 'Limited' -or [string]$Task.Settings.MultipleInstances -ne 'IgnoreNew' -or $Task.Settings.ExecutionTimeLimit -ne 'PT0S' -or $Task.Settings.RestartCount -ne 0 -or $Task.Triggers.Count -ne 1 -or $Task.Triggers[0].CimClass.CimClassName -ne 'MSFT_TaskLogonTrigger' -or -not (CurrentSidMatch $Task.Triggers[0].UserId)) { throw 'TASK_CONFIGURATION_MISMATCH_DO_NOT_START' }
[ordered]@{task_name=$Name;state=[string]$Task.State;configuration_verified=$true;started=$false;raw_market_values_output=0;economic_values_output=0;real_orders=0} | ConvertTo-Json -Compress
