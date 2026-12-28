#!/bin/sh
set -eu
# From R09 directory, in a scratch copy. Fetch first if needed.
mkdir -p unique pilot
python pilot.py
mv candidates.csv correlation.csv jobs.csv panels.json paths.csv periods.csv priors.csv progress.csv stats.csv tests.csv pilot/
python run.py
python unique.py
python breadth.py
python efficiency.py
python verify.py
