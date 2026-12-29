$ErrorActionPreference='Stop'
$Identity=[System.Security.Principal.WindowsIdentity]::GetCurrent()
$Actions=[ordered]@{
 'DF-FR-USDM-Research-Host-R1'='-d NorthStarUbuntu -- /bin/sh /home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/foreground-host.sh'
 'DF-FR-USDM-Lane-002-Research-Host-R1'='-d NorthStarUbuntu -- /bin/sh /home/northstarlab/df-fr-usdm-parameterized-source-20261229-private/foreground-host.sh lane-002'
}
function CurrentSidMatch([string]$Account) {
 if($Account -notmatch '\\'){$Account="$env:COMPUTERNAME\$Account"}
 return ((New-Object System.Security.Principal.NTAccount($Account)).Translate([System.Security.Principal.SecurityIdentifier]).Value -eq $Identity.User.Value)
}
$Results=@()
foreach($Name in $Actions.Keys){
 try {
  $t=Get-ScheduledTask -TaskName $Name
  if([string]$t.State -ne 'Ready' -or @($t.Actions).Count -ne 1 -or $t.Actions[0].Execute -ne 'C:\Windows\System32\wsl.exe' -or $t.Actions[0].Arguments -ne $Actions[$Name] -or -not (CurrentSidMatch $t.Principal.UserId) -or [string]$t.Principal.LogonType -ne 'Interactive' -or [string]$t.Principal.RunLevel -ne 'Limited' -or [string]$t.Settings.MultipleInstances -ne 'IgnoreNew' -or $t.Settings.ExecutionTimeLimit -ne 'PT0S' -or $t.Settings.RestartCount -ne 0 -or @($t.Triggers).Count -ne 1 -or $t.Triggers[0].CimClass.CimClassName -ne 'MSFT_TaskLogonTrigger' -or -not (CurrentSidMatch $t.Triggers[0].UserId)){throw 'TASK_CONFIGURATION_MISMATCH'}
  Start-ScheduledTask -TaskName $Name
  Start-Sleep -Seconds 3
  $t=Get-ScheduledTask -TaskName $Name;$info=Get-ScheduledTaskInfo -TaskName $Name
  $Results+=[ordered]@{task_name=$Name;status='START_REQUESTED_ONCE';state=[string]$t.State;last_task_result=$info.LastTaskResult;exact_existing_action=$true;current_sid_match=$true;no_registration=$true}
 } catch {$Results+=[ordered]@{task_name=$Name;status='HOLD_NO_RETRY'}}
}
[ordered]@{tasks=$Results;new_task_registrations=0;raw_market_values_output=0;data_hashes_output=0;economic_calculations=0;real_orders=0}|ConvertTo-Json -Depth 5 -Compress

