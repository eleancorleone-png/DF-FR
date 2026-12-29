#!/bin/sh
set -eu
umask 077
set -C
printf '%s\n' '{"status":"SYNTHETIC_STARTED"}' > /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/b-started.json
sleep 9
printf '%s\n' '{"status":"SYNTHETIC_COMPLETED"}' > /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/b-done.json
exit 0
