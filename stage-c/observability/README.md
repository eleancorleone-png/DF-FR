# Stage C fixed synthetic observations, not a new service

Previously fixed source `fada80c76b34a74dcd3cdc446c16af185439e31e` and C draft C5 specify one read-only Owner report, rather than independent new dashboards. The actual existing normal mock, UNKNOWN mock and artificial source/ledger binding each already implement their independent read-only reconciliation. The missing component is a minimal unified consumer of those observations; no new ledger, state machine, service, task pool, or repair routine is necessary.

`mock_observation.py` runs only the previous fixed CLI `reconcile` verbs with six exact source SHA256 pins, before and after observation. It consumes three explicit, small, closed artificial database snapshots in sequence. There is no actual account, credential, network, exchange, trade, resource purchase, or new strategy. Snapshot identity, event and posting truth are left to their original reconciliation/oracle code, not duplicated here. Missing, corrupted, wrong-app, sidecar-present, changed, unavailable or source-pin mismatch returns HOLD; a correctly reconciled but unresolved UNKNOWN is explicitly HOLD, not treated as an inconsistency or resolved outcome. Normal stopped fixture still reports its stopped flag. There is no automatic repair or recovery authorization.

Report partitions keep their own scope, synthetic values and snapshot hash; no total balance, portfolio or common monetary units are inferred. Even successful `RECONCILED_PARTITIONS_ONLY` is not cross-partition consistency, current live time, actual recovery, an atomic multi-DB snapshot, or formal C acceptance. Checks support known closed local fixtures; no guarantees against concurrent writers or hostile replacement. Source pin checks are local integrity evidence, not an OS security sandbox.

For fixed GitHub tree layout, use the source directory `stage-c/` at the pinned commit, with the three already-authorized artificial DBs locally available:

```
python -B mock_observation.py --archive-root /local/fixed/stage-c \
    --fixed-execution /local/normal.sqlite \
    --fixed-unknown /local/unknown.sqlite \
    --bound-artificial-ledger /local/bound.sqlite
```

Exit 0 only means three independently reconciled artificial partitions with no unresolved flags; exit 2 means HOLD. No data mutation. The new tests build a temporary layout of the exact archived source, call the actual CLI against original synthetic DBs and disposable negative-control copies, and check original source and database hashes unchanged. Completed old trajectories are not rerun; a fresh UNKNOWN prefix uses only init plus fixed first event to demonstrate unresolved HOLD. The validated result is a potential C5 read-only source for the existing Owner Console; no UI, real recovery orchestration, real time, actual operator permission or deployment is delivered. A product-level control plane still needs independently verified authority and real source/application semantics, not additional unrelated artificial scenarios.
