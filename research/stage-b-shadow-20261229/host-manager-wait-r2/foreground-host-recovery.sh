#!/bin/sh
# Isolated candidate; not installed. Same source host, no service restarts here.
set -eu
umask 077
ROOT=/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/lane-01
UNIT=df-fr-spot-reference@lane-01.service
exec 9>"$ROOT/foreground-host.lock"
flock -n 9 || exit 73
hold() { [ -e "$ROOT/permanent-hold.json" ] || [ -L "$ROOT/permanent-hold.json" ]; }
epoch() { timeout --kill-after=1s 2s systemctl --user show -p UserspaceTimestampMonotonic --value 2>/dev/null; }
state() { timeout --kill-after=1s 2s systemctl --user show "$UNIT" -p ActiveState --value 2>/dev/null; }
valid_epoch() { case "$1" in ''|*[!0-9]*|0) return 1;; *) return 0;; esac; }
hold && exit 78
original=$(epoch) || exit 78
valid_epoch "$original" || exit 78
# Exactly the old initial start; no further start command in the loop.
timeout --kill-after=1s 5s systemctl --user start "$UNIT" >/dev/null 2>&1 || :
active_seen=0
misses=0
dead=0
while :; do
 hold && exit 78
 if current=$(epoch) && valid_epoch "$current" && now=$(state); then
  # New manager epoch cannot establish whether a user stopped the service.
  [ "$current" = "$original" ] || exit 78
  if [ "$misses" -gt 0 ]; then
   # After an observed manager outage only confirmed still-active original
   # unit can continue. Do not start inactive/failed/unknown units.
   case "$now" in active|activating|reloading) ;; *) exit 78;; esac
   misses=0
  fi
  case "$now" in
   active|activating|reloading) active_seen=1;dead=0;;
   deactivating) active_seen=0;dead=0;;
   inactive) active_seen=0;dead=$((dead+1)); [ "$dead" -lt 2 ] || exit 0;;
   failed) active_seen=0;dead=$((dead+1)); [ "$dead" -lt 2 ] || exit 78;;
   *) exit 78;;
  esac
 else
  # No waiting unless original service was observed active; never infer
  # source refusal or override an observed stop. 15 polls, 2s sleep; each query bounded by timeout+kill grace.
  [ "$active_seen" -eq 1 ] || exit 78
  misses=$((misses+1))
  [ "$misses" -lt 15 ] || exit 78
 fi
 sleep 2
done
