# Spot research service cutover runbook (not executed)
Source: BINANCE_SPOT SOLUSDT 1m, public data-only WS. No orders/accounts.
Prior bounded R2 watchdog PID367 must be absent; do not kill it. Root confirms terminal outcome and explicitly chooses cutover.
No private market contents are printed or copied.

Files in this directory fixed:
- service.py SHA489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49
- df-fr-spot-research.service SHA cda74c0f82a83c56974fff88f72145d2b29d3890871540398f6d20c2b33cbe00
- foreground-host.sh SHA faf100b9000ee2ea8461f387c293c195bfebda598ac4ac8c70531a0cd0fc97be

Linux: ordinary current user, no sudo. Verify fixed hashes and no permanent-hold.json or live.sqlite before first cutover; prior R2 process absence; verify original user's manager running, no same unit linked or task name.
Write mode0600 cutover-authorized.json exclusively (x/flush/fsync and fsync parent), only after explicit parent authorization. Exact JSON fields:
{"status":"OWNER_AUTHORIZED_SPOT_CUTOVER","source":"wss://data-stream.binance.vision:443/ws/solusdt@kline_1m","service_code_sha256":"489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49","prior_bounded_process_ended":true}
Then systemctl --user link <directory>/df-fr-spot-research.service; systemctl --user daemon-reload. No enable/start separately.
Windows current user Task Scheduler: exact unique DF-FR-Spot-Research-Host-R1; action C:\Windows\System32\wsl.exe arguments:
-d NorthStarUbuntu -- /bin/sh /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-service-r1/foreground-host.sh
Principal current WindowsIdentity.Name, Interactive, Limited; trigger AtLogOn current user, settings MultipleInstances IgnoreNew, ExecutionTimeLimit zero, no task restart. Register without Force; start exact task once.
Foreground host issues one systemd start then only queries state while active/activating/reloading/deactivating; confirms two inactive/failed polls before exit. Host does not restart actual service. systemd controls 60s retry, 3/900s burst limit, permanent exit78. The local service source lock and SQLite writer fence prevent duplicated source session; the host lock prevents duplicate host. Source and other markets use independent service and host task.
Safe checks: exact task State/LastTaskResult; systemctl --user show df-fr-spot-research.service -p ActiveState -p SubState -p NRestarts -p ExecMainStatus; local J.status on live.sqlite only returns counts/technical flags; permanent-hold.json contains fixed error category only. No journalctl/raw service output/DB rows/market values or hashes to model.
Stop: systemctl --user stop df-fr-spot-research.service (no restart); wait task exit, optionally Stop-ScheduledTask exact task if still running; to cancel future logon start Unregister-ScheduledTask exact task and systemctl --user disable exact unit. Preserve DB, HOLD, lock, evidence; no reactivation from a HOLD marker. No OS restart/logoff proof.
