#!/bin/sh
set -eu
umask 077
R=/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-control-r1
exec 9>"$R/host-probe.lock"
if ! flock -n 9; then exit 73; fi
set -C
printf '%s\n' '{"status":"SYNTHETIC_FOREGROUND_HOST_STARTED","market_connections":0}' > "$R/host-entered-technical.json"
systemd-run --user --wait --unit=df-fr-synth-host-probe-r1 --property=RuntimeMaxSec=15s /usr/bin/sleep 10 >/dev/null 2>&1
printf '%s\n' '{"status":"SYNTHETIC_HOST_AND_SERVICE_COMPLETED","market_connections":0}' > "$R/host-completed-technical.json"
