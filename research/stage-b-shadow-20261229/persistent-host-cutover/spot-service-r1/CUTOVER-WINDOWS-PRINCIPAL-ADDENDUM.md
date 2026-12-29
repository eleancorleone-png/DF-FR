# Cutover addendum: Windows principal normalization (read-only U source evidence)
The Windows scheduler can return a shorter principal name than the account name used
at registration. Compare the actual Windows security identity, not the textual name.
The independent already-running DF-FR-USDM-Research-Host-R1 task was read-only checked:
same current SID=true, Interactive=true, Limited=true, IgnoreNew=true, ExecutionTimeLimit=PT0S, restartCount=0, triggerCount=1, State=Running. No SID or secret is output.

For the first Spot registration, in the SAME PowerShell invocation after successful
new registration and before the sole Start-ScheduledTask, use the exact current
identity equality logic (never print either SID):

```powershell
$t = Get-ScheduledTask -TaskName 'DF-FR-Spot-Research-Host-R1' -ErrorAction Stop
$currentSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$raw = $t.Principal.UserId
if ($raw -match '^S-1-') {
    $taskSid = New-Object System.Security.Principal.SecurityIdentifier($raw)
} else {
    $taskSid = (New-Object System.Security.Principal.NTAccount($raw)).Translate([System.Security.Principal.SecurityIdentifier])
}
if (-not $currentSid.Equals($taskSid)) { throw 'TASK_PRINCIPAL_MISMATCH_NO_START' }
if ($t.Principal.LogonType.ToString() -ne 'Interactive' -or
    $t.Principal.RunLevel.ToString() -ne 'Limited' -or
    $t.Settings.MultipleInstances.ToString() -ne 'IgnoreNew' -or
    $t.Settings.ExecutionTimeLimit -ne 'PT0S' -or
    $t.Settings.RestartCount -ne 0 -or
    @($t.Triggers).Count -ne 1) { throw 'TASK_SETTINGS_MISMATCH_NO_START' }
# Include the exact action/one trigger checks already specified in CUTOVER.md.
# If State is Running, do not issue another Start; verify the existing service.
if ($t.State.ToString() -ne 'Ready') { throw 'TASK_NOT_NEW_READY_NO_START' }
# Only the same initial invocation which successfully registered a previously
# absent task may make this one initial Start; do not rerun after failure.
Start-ScheduledTask -TaskName 'DF-FR-Spot-Research-Host-R1'
```

Before registration, refuse if the exact task already exists; no Force, repeated
registration, automatic repair, or repeated Start. If the initial task was
registered but any subsequent verification is uncertain, leave it intact,
check its current task and service state read-only and report; do not restart.
Actual U task identity check was read-only, no U process/task modifications.
No Spot service, task, cutover marker, or market connection was started here.
