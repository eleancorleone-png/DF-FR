# DF-FR runtime W0 (preparation only)

This directory is the first installable, standard-library-only entry point for DF-FR, created under the approved **non-frozen Stage B engineering preparation**. It is not a financial simulator, an executable strategy registry, Stage A acceptance or Stage B activation. `branch=A/B` on a synthetic fixture denotes an isolated fixture label, not a formal running stage. C, real-market, strategy execution, native/fast arms and external data access are unsupported and refused. `real_orders=0`, qualification NOT_EVALUATED. Original historical code and frozen results are untouched.

## Reproduce the new fixture tests (Python 3.12.16 measured; 3.13 unverified)

Use a pre-existing authorized environment with setuptools 84.2.1 and wheel 0.48.0; no new paid resource or network fetch is required. Build and install in separate scratch directories, not the host's system environment:

```
python -m pip wheel --no-deps --no-index --no-build-isolation --wheel-dir wheelhouse .
python -m venv --without-pip .fixture-venv
python -m pip --python .fixture-venv/bin/python install --no-index --no-deps wheelhouse/*.whl
.fixture-venv/bin/df-fr validate fixtures/alpha.json
.fixture-venv/bin/df-fr plan fixtures/alpha.json
.fixture-venv/bin/df-fr run fixtures/alpha.json
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -v
```

Use platform-appropriate venv paths. No package publishing is requested or performed. The CLI reads exactly the supplied bounded JSON configuration (inline explicitly labelled synthetic rows); rejects unknown fields, duplicate JSON keys, nonfinite or excessive input, wrong source hash, future availability, invalid time windows/timing and non-enabled adapters. The values are arbitrary fixture integers, never financial quantities. The synthetic adapter reports only count/sum/min/max; no strategy, investment, valuation, or simulated order logic. The digest is a consistency identifier, not proof of provenance or a trusted timestamp. No network code or arbitrary executable hooks. Configuration trust and real source custody are not implemented.

## Contract and limits

One immutable parsed RunSpec, explicit experiment/run/branch, source/hash/effective time, window and decision time, market label/timeframe/rule, row event/availability, explicit non-applicable strategy/feature/model/state/accounting, seed, row/worker budget. Deterministic plan and fixture result. Bounds: 128 KiB config, ≤1024 rows, one worker, ≥60 s fixture cadence, UTC. No global authoritative clock, registered assets, task persistence, wall time budget enforcement, durable output, risk calculation, market adapter or authoritative ledger. The synthetic cadence is a test input property, not a new Stage A acceptance gate. A payload label alone cannot establish that arbitrary data are synthetic; this engineering entry is not a permission or privacy boundary for real data. Only provided synthetic fixtures were tested. Future real adapters require independent qualification; do not simply change this scope switch.

### Integration dependencies

See `dependency-evidence.json` for the actual archived source references. `pyproject.toml` locks build tools, no runtime dependencies. The existing fast, native, and historical backend are **not integrated** in W0. Retain fixed files for regression, not as a generic CLI invoking legacy code. W1 is the next eligible work: single-node persistent task admission, commits, exact idempotent receipt, restart and diagnostics using the existing SQLite/P1-C recovery approach, on fresh synthetic fixtures. No access to currently frozen out-of-sample blocks.
