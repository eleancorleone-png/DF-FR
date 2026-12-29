#!/bin/sh
set -eu
umask 077
if [ ! -e /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/d-first.json ]; then
 printf '%s\n' '{"status":"FIRST"}' > /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/d-first.json
 exit 75
fi
sleep 6
printf '%s\n' '{"status":"DONE"}' > /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/d-done.json
