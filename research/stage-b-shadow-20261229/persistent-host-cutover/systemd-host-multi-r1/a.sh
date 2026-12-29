#!/bin/sh
set -eu
umask 077
set -C
printf '%s\n' '{"status":"SYNTHETIC_STARTED"}' > /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/a-started.json
sleep 2
printf '%s\n' '{"status":"SYNTHETIC_COMPLETED"}' > /home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-host-multi-r1/a-done.json
exit 78
