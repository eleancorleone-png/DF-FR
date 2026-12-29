#!/bin/sh
set -eu
umask 077
ROOT=/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1
UNIT=df-fr-host-synthetic-d-r1.service
exec 9>"$ROOT/foreground-host.lock"
flock -n 9 || exit 73
# Host makes exactly one start request. All future restart decisions belong
# to systemd and its service-specific permanent-HOLD policy.
systemctl --user start "$UNIT" >/dev/null 2>&1 || :
dead=0
while :; do
 state=$(systemctl --user show "$UNIT" -p ActiveState --value 2>/dev/null) || exit 78
 case "$state" in
  active|activating|reloading|deactivating) dead=0;;
  inactive|failed) dead=$((dead+1)); [ "$dead" -lt 2 ] || exit 0;;
  *) exit 78;;
 esac
 sleep 2
done
