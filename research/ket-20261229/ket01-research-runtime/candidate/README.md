# DF-FR runtime W0 + W1-1 (preparation only)

This directory is the first installable, standard-library-only entry point for DF-FR, created under the approved **non-frozen Stage B engineering preparation**. It is not a financial simulator, an executable strategy registry, Stage A acceptance or Stage B activation. `branch=A/B` on a synthetic fixture denotes an isolated fixture label, not a formal running stage. Stage C, real trading, executable strategy qualification and remote market acquisition are unsupported and refused. Scoped native/fast synthetic controls and fixed historical development-only reads are documented below; none constitutes formal Stage A or B acceptance. `real_orders=0`, qualification NOT_EVALUATED. Original historical code and frozen results are untouched.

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

One immutable parsed RunSpec, explicit experiment/run/branch, source/hash/effective time, window and decision time, market label/timeframe/rule, row event/availability, explicit non-applicable strategy/feature/model/state/accounting, seed, row/worker budget. Deterministic plan and fixture result. Bounds: 128 KiB config, ≤1024 rows, one worker, ≥60 s fixture cadence, UTC. The direct W0 path has no task persistence or durable output; W1-1 adds the separate local synthetic task receipt path described below. Neither path has a global authoritative clock, registered assets, wall time budget enforcement, risk calculation, market adapter or authoritative financial ledger. The synthetic cadence is a test input property, not a new Stage A acceptance gate. A payload label alone cannot establish that arbitrary data are synthetic; this engineering entry is not a permission or privacy boundary for real data. Only provided synthetic fixtures were tested. Future real adapters require independent qualification; do not simply change this scope switch.

### Integration dependencies

See `dependency-evidence.json` for the actual archived source references. `pyproject.toml` locks build tools, no runtime dependencies. The existing fast, native, and historical backend are **not integrated** in W0. Retain fixed files for regression, not as a generic CLI invoking legacy code. W1-1 implements single-node persistent admission and exact replay using P1-C principles on fresh synthetic fixtures; long-worker recovery and qualification registry remain to be implemented. No access to currently frozen out-of-sample blocks.

## W1-1 synthetic persistent task path (0.1.1)

The direct W0 adapter is now extracted unchanged into `engine.py` and used by the single-host SQLite receipt store, not a second financial engine. Run in a new scratch directory; the example database is for synthetic tasks only. The store refuses an existing path at creation; no overwrite or repair.

```
.fixture-venv/bin/df-fr task-init scratch-tasks.sqlite
.fixture-venv/bin/df-fr task-submit scratch-tasks.sqlite fixtures/alpha.json
# Copy the task_key from the previous structured reply (never a real order id).
.fixture-venv/bin/df-fr task-run scratch-tasks.sqlite TASK_KEY
.fixture-venv/bin/df-fr task-status scratch-tasks.sqlite TASK_KEY
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_tasks.py -v
```

Reuses transaction principles from fixed P1-C-R1 `research/df-fr-r25-p1-20261226/p1c-r1/shared_recovery.py`, blob `0678819373ce3479a199acbeb04b368b6fa40b31`: exclusive create, single transaction, durable result before acknowledged success, read-back/replay and explicit mismatch refusal. W1-1 adds a new contract-specific store (`PENDING/COMPLETED` only). Canonical RunSpec is stored by value; `(experiment,branch,run)` digest keys admission, changed config under same key is refused. One SQLite write transaction checks existing state, evaluates only the tiny deterministic fixture, persists one receipt and status, then commits. Subsequent execution of that same task returns stored receipt rather than running adapter again. Rows are not an authoritative financial ledger. In addition to the two stored digests, an independent integer loop verifies the tiny fixture outcome, rejecting coherently rehashed wrong results without calling the adapter again. SQLite checks are not an authentication mechanism against a writer with database access. No automatic recovery of an incomplete/corrupted store.

The tests use new temporary stores, two threads/processes on one host, and two actual child-process exits before/after commit to test rollback and receipt acknowledgement loss. The fault hook is an internal test-only callable, not a configuration/CLI field; never use it in service code. No power loss, long-running worker, node failover, live WAL sync, POSIX/Windows mixed-host properties, authenticated control, external delivery, retries of non-idempotent work, production event log or true registry are established. Holding the transaction during a bounded fixture is deliberately **not** the future design for native long work; a durable claim/recovery contract must be validated separately. No leases, background scheduling, network service or model calls. W1 qualification/registry, worker orchestration, financial ledger integration, and W2 actual continuous market shadow remain unimplemented. Stage A/locked OOS untouched; Stage B not active, C unauthorized.

## W1-2 synthetic research asset evidence references (0.1.2)

Same authorized local synthetic SQLite store, optional additive tables initialized transactionally. Existing W1-1 tables untouched. This is a small RKA evidence-register projection patterned on v0.1 `schemas/research-asset-contract-v0.1.json` (fixed blob `012f1188bc3aadd678b99bee7fa14713403fef1c`) and P0/P3B rejection/time principles, **not** a complete schema validator, trusted wall clock, real registry authority, strategy/ESA qualification, or financial decision system. RKA evidence may be registered only from a completed synthetic fixture in the same DB with exact immutable RunSpec, receipt, result and source identifiers. Version conflict is refused. `known_epoch`, `effective_epoch`, `valid_until_epoch` are explicit *synthetic logical test values* (not actual market availability); matching is deterministic as of the given synthetic epoch. A later-known revocation does not change the earlier visible result; a future-effective revocation applies only after it becomes effective. Revocation metadata is retained, not overwritten. Expiry and bad evidence are refused as appropriate. No positive ESA, no economic claim; ESA request always refused, even if research evidence available. No data or orders are accessed or submitted. Source authority and actual chronologically qualified execution remain future work.

```
.fixture-venv/bin/df-fr registry-init scratch-tasks.sqlite
# TASK_KEY is from a completed synthetic task in the same DB.
.fixture-venv/bin/df-fr registry-register scratch-tasks.sqlite fixture-rka 1 TASK_KEY 3 2 10
.fixture-venv/bin/df-fr registry-match scratch-tasks.sqlite fixture-rka 1 3 research
.fixture-venv/bin/df-fr registry-match scratch-tasks.sqlite fixture-rka 1 3 esa
.fixture-venv/bin/df-fr registry-revoke scratch-tasks.sqlite fixture-rka 1 6 4
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_registry.py -v
```

No automatic version migration, no current true strategy registry or authority; no global timestamp or authenticated append-only signature. A collaborator with full database writes is outside the corruption test threat model. Historical visibility is verified for well-formed records, and corrupted evidence stops queries instead of hiding errors. The DDL, task evidence and reference live in one task store. The W0/W1-1 fixed commits remain reproducible. Long worker, restart/claim boundaries, real/private authorized market adapters, actual cost science, mobile Owner integration and HA remain pending; no OOS read.

## W1-3 separated synthetic compute / commit (0.1.3)

Reuse the same local task store and the same fixture adapter. A new additive claim table separates short claim transaction, bounded pure fixture computation outside the write transaction, and fenced receipt commit. This is only a foundation for future long-worker integration. It cannot run native work, externally visible actions, financial order or account operations; worker identity and generation are local logical values, not credentials or proof that a real executor has stopped. No timers, lease expiry, automatic reclaim, long-worker host control or distributed coordination. Explicit `worker-fence-fixture` is lawful only for this pure computation where stale workers can lose the commit race without external consequences; **do not reuse as automatic takeover for external writes**. Repeated computation is possible, but the single result is validated by the independent fixture oracle and one receipt is committed. Old generation cannot commit after fencing. Direct `task-run` refuses a pending task with a managed claim, avoiding alternate-path commits. `worker-run` returns stored receipt on known committed same generation. A same-generation concurrent caller racing the precheck/compute boundary can receive CLAIM_NOT_CURRENT rather than REPLAY; no duplicate commit follows. The oracle is factored once in `engine.expected_fixture_receipt`, independent of `run_fixture`.

```
.fixture-venv/bin/df-fr worker-init scratch-tasks.sqlite
.fixture-venv/bin/df-fr worker-claim scratch-tasks.sqlite TASK_KEY local-fixture-worker
# Use generation from the claim output, for this synthetic task only.
.fixture-venv/bin/df-fr worker-run scratch-tasks.sqlite TASK_KEY local-fixture-worker GENERATION
.fixture-venv/bin/df-fr worker-status scratch-tasks.sqlite TASK_KEY
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_worker.py -v
```

Tests prove claim conflicts, reopen, same-generation replay, a synthetic child exiting after claim, explicit fenced recovery, stale computation rejection while an independent sibling finishes, and receipt-to-RKA binding. The pause case is a fixture subprocess waiting after computation; no actual native long-duration work, scheduler, OS-level liveness or physical machine fault is claimed. No new dependencies. Production failure-state logging, long engine adapters and justified recovery authority remain open before general runtime use. Existing Stage A archives and all frozen sample data remain untouched.

## W2-1 normalized synthetic bar source and causal observation catalog (0.2.0)

Reuses exact D2/D3 source-time and provenance principles from fixed source blobs `8d2b47107cea2586f0b06c961eaefb3ee6cc9aed` and `e2ec58c439c812912f6227cab1b343a86d0b1016`. One optional additive catalog in the existing task SQLite store. Accepts only a supplied inline `df-fr/synthetic-bar-source/v0.1` payload with synthetic venue/instrument and source ID; integer raw ms/us encoding, exact inclusive-close→exclusive microsecond conversion, tagged interval ≥60s, bounded decimal OHLCV strings and source rows digest. Canonical bar identity includes venue/instrument/timeframe; multiple raw observations can bind the same bar, with separate raw units and availability. Duplicate source is replay, changed source or conflicting canonical bar rolls back; no gap filling. Null availability is unknown, never inferred. Causal view exposes only bars with at least one known eligible observation as of the given timestamp; not-yet-available contents and counts are omitted. Tests use fresh synthetic times, multiple venues/instruments, two raw timestamp encodings, no actual market access. Existing data-source licenses and real time provenance must be independently verified before actual feed use.

```
.fixture-venv/bin/df-fr catalog-init scratch-tasks.sqlite
.fixture-venv/bin/df-fr catalog-ingest scratch-tasks.sqlite supplied-synthetic-source.json
# Use series digest returned by ingest and a synthetic decision timestamp in microseconds.
.fixture-venv/bin/df-fr catalog-observe scratch-tasks.sqlite SERIES DECISION_US
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_catalog.py -v
```

This is **not** an active B shadow service. The shape represents a fixture, not an exchange schema or legal data access proof; caller-supplied timestamps and labels are not authenticated. It does a full same-store source/observation audit and simple in-memory view, bounded per source only; not acceptable for unbounded real streaming volume without measured selective/incremental validation and retention. Catalog view filter is not independent OOS custody (the synthetic audit reads all supplied records internally). No actual feed/network or raw-data acquisition, price prediction, execution/strategy adapter, order, financial ledger, or continuous service. D4-N/native evidence remains retained but not run or integrated this round. Future W2 real adapter must preserve market-rule semantics, actual observed availability, privacy/source rights and independent OOS separation; W3 projection and W4 HA pending. Stage A remains HOLD and its independent tasks continue unchanged.

## W3-1 live local seven-domain projection (0.3.0)

This is a read-model adapter for the *existing* seven-domain Owner Console shape (`project-seven-domain-read-model.py` fixed blob `126f56790cdaf3997041d3cacdcc54c27b5a074c`; existing virtual ledger projection `7b27206d92c7ab44d43d4b083311530dd67d1946`). It emits the same domain names and row fields, with new typed local-runtime source records, version and read timestamp, not the old static aggregates. It does **not** replace or publish a private Site. The old Stage A actual aggregate and virtual account evidence must remain separate from the new synthetic run status. No new Site, browser/Android test, authenticated Owner access or actual account/order drilldown in this iteration.

```
.fixture-venv/bin/df-fr runtime-status scratch-tasks.sqlite --limit 20
# Optional next_cursor from prior read; cursor is only for the local fixture task table.
.fixture-venv/bin/df-fr runtime-status scratch-tasks.sqlite --limit 20 --after CURSOR
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_projection.py -v
```

Projection opens read-only SQLite and transactionally reads current counts for task state, claim state, research references and observations. Task receipt/state relational consistency and paginated task metadata checked; no raw payloads. Counts are table counts, not as-of eligible counts or proof of a live process, nor authenticated market/financial facts; full independent source re-audit of optional tables is not performed by the view. Partial schema returns INCONSISTENT; uninitialized/missing fields return null, clearly different from observed zero. Query timestamp is local read time, not independently verified event freshness; actual CPU/billing unknown. No write, no control actions, no server/network, no authorization feature in this function. Pagination uses task-key hash order, not chronology or a global snapshot across calls; exact content verification applies to the selected page only. Owner UI integration still requires separately verified binding to this adapter and correct A/B data scopes/permissions on the existing Site. Stage A original console and frozen tasks unchanged.

## W4-1 same-host synthetic verification snapshot (0.4.0)

Reuse SQLite's online backup API and the earlier single-host integrity/transaction evidence. One newly created exclusive private-local bundle directory with `snapshot.sqlite` and hash/size/count manifest written last. Exact restore to a separately reserved file verifies bytes and structural SQLite integrity/FK/allowed table names/cardinality. Marker `VERIFICATION_ONLY` prevents supported application mutation paths on the copy; the original continues independently. The marker is not authenticated or OS-enforced, and cannot authorize takeover. Neither restored copy nor snapshot can be used as an authority via the current CLI. No automatic deletion or overwrite on failure. An absent/incomplete manifest is not valid. Partial failed output may remain; restore destination publication is not atomic, and the 64MiB verification limit is not a preflight backup allocation bound.

```
.fixture-venv/bin/df-fr snapshot-create scratch-tasks.sqlite new-fixture-bundle
.fixture-venv/bin/df-fr snapshot-verify new-fixture-bundle
.fixture-venv/bin/df-fr snapshot-restore new-fixture-bundle new-verification-copy.sqlite
.fixture-venv/bin/df-fr runtime-status new-verification-copy.sqlite
DF_FR_TEST_CLI="$PWD/.fixture-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_snapshot.py -v
```

This is not a full semantic integrity audit of each record, authentication, encryption or data privacy guarantee. Only synthetic stores, same underlying host, no network transfer, no syncing live SQLite/WAL. Actual tests show original DB unchanged by snapshot, source continuation *after* snapshot, copy retains old state, no overwrite, corrupted hashes and extra tables refused and supported write APIs refuse copy. No actual concurrent writes during backup, interrupted snapshot publication, physical power loss, real cross-node synchronization, long-running worker takeover, distributed authority or failover/RPO/RTO validation. User device access, data-license terms/permissions and actual storage resources remain separate prerequisites. Do not use `snapshot-restore` to activate a real trading or authoritative worker node. Stage A data and pending OOS have not been touched.

## W2-2 actual native engine observation adapter (0.4.1)

A verified connection from the new normalized catalog to actual NautilusTrader, reusing the existing D4-N observation pattern at fixed blob `2a12e7386ab575b5ab00c5d32de714071412fbf2`, not re-running the frozen historical fixture. `environment-locks/native-cp313.lock` is the exact existing hash-lock from `research/df-fr-r25-d4-native-runtime-20261226/requirements.lock` (SHA-256 `a6e74e29538e0954ddefcd303b3db33201c686df9751adedc517ea56f6dda3da`). Actual independent Python 3.13.5 environment installed official `nautilus-trader==2.0.0rc11` with hashes, then local runtime wheel. Standard runtime stays dependency-free; native is lazy optional import, separate process/environment, no new finance logic. No paid API/resource. This RC is not appropriate for any actual capital.

```
# In authorized isolated scratch, prepare the exact existing native environment.
uv venv --python /usr/bin/python3.13 native-venv
uv pip install --python native-venv/bin/python --require-hashes --no-build -r environment-locks/native-cp313.lock
uv pip install --python native-venv/bin/python --offline --no-deps local-wheelhouse/df_fr_runtime-0.4.1-py3-none-any.whl
# DB is the current synthetic catalog and SERIES is its canonical series digest.
native-venv/bin/df-fr native-observe scratch-tasks.sqlite SERIES SYNTHETIC_DECISION_US
DF_FR_TEST_CLI="$PWD/native-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_native_observe.py -v
```

Fresh fixture tests exercise actual BacktestEngine callbacks for 1m and 5m separate series, exact OHLCV and close event time vs observed availability arrival/callback clock. Deduplicated bars can carry two source observations; earliest known eligible observation used. Unknown/future only rejected; partial available prefix correctly observed; incompatible precision and arrival reordering refused. Explicit testkit BTCUSDT.BINANCE *fixture proxy* in each isolated run, not real venue mapping or combined multi-asset execution. Trade/bar execution both disabled; no order hooks, asserts zero orders/fills/positions and unchanged virtual starting wallet; `qualification=NOT_EVALUATED`. No real-data/strategy search/API/trading; frozen OOS not accessed. Broader native numeric ranges/constructors, interval/market adapters, actual availability, private source rights, persistent native-worker integration and financial simulation remain unverified. Existing W0-W4 synthetic foundation retained; actual native binding is observation only, not a formal Stage B run.

## W2-3 persistent native observation via shared RunSpec/worker (0.4.2)

No second task/store system. `native-submit` captures the currently visible synthetic catalog view, normalized bars, known timestamps, ordinal source references and manifest/observation digests **by value** in the versioned `df-fr/native-observe-spec/v0.1` adapter. It does not query the mutable catalog again during execution. Same experiment/branch/run identity with a changed captured view is refused. Existing integer RunSpec v0.1 and direct receipts remain byte-compatible. The generic file entry points (`validate/plan/run/task-submit`) refuse the native spec; the explicit catalog-capture path is required. This is a synthetic fixture integrity convention, not a trusted data confidentiality/authentication boundary; Python functions are not permission enforcement.

```
native-venv/bin/df-fr native-submit scratch-tasks.sqlite exp run A SERIES SYNTHETIC_DECISION_US
# Copy returned TASK_KEY; use the prior worker-init/claim steps in the same DB.
native-venv/bin/df-fr worker-claim scratch-tasks.sqlite TASK_KEY fixture-native
native-venv/bin/df-fr worker-run scratch-tasks.sqlite TASK_KEY fixture-native GENERATION
# In the stdlib-only core environment, no native engine needed for persisted read/replay:
core-venv/bin/df-fr task-status scratch-tasks.sqlite TASK_KEY
```

Actual native engine runs only in the pinned optional isolated environment, computes outside SQLite write transaction; one validated receipt commits under the existing worker generation. No synchronous direct native compute under W1-1's write transaction. A separate stdlib oracle checks the expected observation callbacks, exact OHLCV/time/arrival, source refs, unchanged virtual wallet, no orders/fills/positions/network/authorization, result and full receipt bytes without running native. Supports replay/inspection, RKA research-only reference, seven-domain paged scope and a verification-only backup in the dependency-free core. Stale generation, rehashed incorrect execution counts and missing native dependency cause refusal/no result; explicit pure-computation recovery may re-run observation but prevents duplicate commit. Same-source digest is of whole provided canonical synthetic source (may include unavailable rows), visible row payload excludes future data. Catalog audit reads all supplied synthetic rows internally; this is not independent OOS isolation, actual source custody, trusted time or access control. No true finance/strategy simulation, market endpoint, external writes or long-lived process. The test integration uses fresh synthetic catalog rows and no prior market experiments.

## W2-4 exact existing FR032 virtual execution control (0.4.3)

This integrates the existing archived native execution code into the installable package without changing it: `legacy/fr032_native.py` exact source from `research/financial-lab/DF-FR-032-source.json` blob `09da21a01417e8384320dfe7d28e7e1cb7d1242c`, SHA-256 `c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61`. The source's historical license provenance is preserved; no blanket relicensing or external package publication. The wrapper validates this fixed SHA before import and calls only existing `run_case`, not historical manifest/main or any new generator/search. It uses one newly constructed, arbitrary 120-bar synthetic execution control with predefined signals purely to exercise transitions, not a strategy or an economic claim. Original fixed experiments are not re-run. The legacy source uses the actual native BacktestEngine testkit proxy with deterministic fill model, fixed synthetic depth/spread/fee and independent integer oracle (all 120 rows), never a live execution client.

```
native-venv/bin/df-fr native-virtual-control
DF_FR_TEST_CLI="$PWD/native-venv/bin/df-fr" DF_FR_CORE_CLI="$PWD/core-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_virtual_control.py -v
```

Actual new control: 10 virtual submissions, 8 virtual fills, 2 partial, 2 zero-fill cancels, total 4 cancels; independent exact event, balance, fee and risk-decision path verification. Arbitrary synthetic fee/equity outputs are not real performance or recommendation. Zero real market requests/orders, open orders zero. Repeat byte-identical, missing native dependency refused. This control is a bounded engineering validation only. It is not yet a general catalog-to-financial-simulation worker/ledger adapter, not the production account engine, nor a real qualified strategy. Real market or C execution not available. The existing persisted observation adapter is separate; the fixed engine control is invoked through the same CLI, not autonomous strategy search. No credentials, frozen OOS, publication or added fees.

## W2-5 shared durable virtual control with full stored ledger (0.4.4)

`virtual-submit` admits exactly one predeclared artificial FR032 control input through a versioned `df-fr/fixed-virtual-control-spec/v0.1` by-value RunSpec. No caller-supplied signals or strategy, no mutable market sources, no generated order, no new candidate search. Exact legacy source remains unchanged. Original direct observation and control commands retain their previous output. Generic config entry points explicitly refuse this adapter, direct transactional compute refuses pending native tasks; actual computation uses the shared pure worker outside a write transaction.

```
core-venv/bin/df-fr virtual-submit scratch-tasks.sqlite exp virtual-control A
core-venv/bin/df-fr worker-claim scratch-tasks.sqlite TASK_KEY fixture-native
native-venv/bin/df-fr worker-run scratch-tasks.sqlite TASK_KEY fixture-native GENERATION
core-venv/bin/df-fr task-status scratch-tasks.sqlite TASK_KEY
```

Actual FR032 output now persisted as full synthetic virtual ledger, original independently computed integer oracle and metrics. The same pinned legacy verifier recomputes the expected oracle from immutable artificial control input and checks the stored native ledger, including orders/fills/events/fees/balances and exact aggregate. It does not invoke BacktestEngine during verification/replay and needs no installed native dependency on the read path. Rehashed wrong cash/receipt and stale generation cannot commit; missing native dependency yields no success; one committed receipt on the scoped pure worker. Existing registry remains research-only, ESA refused; projection distinguishes synthetic virtual control vs native observation and integer fixture; local verified snapshots read back the result without native. No authenticated record authority or blanket nested-field allowlist; the old verifier checks documented financial/event semantics and exact outer envelope, not all novel inner fields or whole-DB forgery. No actual base order, funding/real market guarantee or real transaction. This is still a fixed engineering control, not an actual market strategy, generalized native simulation or fully qualified financial ledger. No prior data/strategies/Stage A OOS are replayed.

## W3-2 verified fixed synthetic virtual account and order drill-down (0.4.5)

The existing Site's v6 virtual ledger field intent is reused for the new shared runtime, not replaced with a new site or a second ledger. `virtual-ledger` obtains the committed `VIRTUAL_CONTROL` receipt with exact old native integer-oracle semantics checked by `_load`, returns explicit exact account balance strings, virtual fees/spread, synthetic mark, order/fill page, decision reasons, source digest and local read time. The seven-domain market projection reports actual number of synthetic virtual-control receipts; formal market virtual ledger still `NOT_INTEGRATED`.

```
core-venv/bin/df-fr virtual-ledger scratch-tasks.sqlite TASK_KEY --offset 0 --limit 20
DF_FR_TEST_CLI="$PWD/native-venv/bin/df-fr" DF_FR_CORE_CLI="$PWD/core-venv/bin/df-fr" python -B -m unittest discover -s tests -p test_ledger_projection.py -v
```

Only local read-only backend contract verified. Exact prior fixed-control result (120 synthetic oracle rows) reused and new drill-down read verified in a dependency-free core. No actual Site publication, Owner identity, real fills, actual positions or remote control; separate from existing Stage A console. Paging exposes explicitly selected synthetic ledger/order fields, no private/raw market data. Missing pending or wrong-scope results rejected, corrupt receipt rejects; read file unchanged. No complete authenticated production ledger or live authority claim. Actual Owner Site v6 remains unchanged; future binding must preserve current private access and A/B separation.

## W2-6 fixed NumPy price/fee/funding proxy through shared worker (0.4.6)

Extracts the existing arithmetic pattern from `research/l1-real-minute-fast-load-20261226/minute-fast-load-arrow.py` blob `dcc9cb192104456d12b4a0d0c0ff65990520ffa4`: two fixed fee arms, mark and trade separate, funding settlement before price-event handling, 1000 initial capital, 100 target notional, floor to 1e-6 lot, forced final flat. Original private file loader, 1,960-candidate grid and old results are not run. This is a **new fixed synthetic proxy control**, 360 artificial time rows, predetermined transitions and three artificial funding events, not a candidate search, fill, capacity or actual market experiment. Source algorithm retained in archive; wrapper adaptation only in permitted project source, no relicense or release. Actual NumPy2.3.5 is optional, evaluated from existing cloud installed environment in a separate test venv with system site packages (not a fully isolated fast lock); no new package download or fees. Independent rational oracle verifies cash, return, drawdown and proxy order counts within 1e-9 float tolerance, without NumPy on core replay. No equivalence claim to exact native fills; these are different accounting/matching scopes.

```
fast-venv/bin/df-fr fast-proxy-control
core-venv/bin/df-fr fast-submit scratch-tasks.sqlite exp proxy-control A
core-venv/bin/df-fr worker-claim scratch-tasks.sqlite TASK_KEY fixture-fast
fast-venv/bin/df-fr worker-run scratch-tasks.sqlite TASK_KEY fixture-fast GENERATION
core-venv/bin/df-fr task-status scratch-tasks.sqlite TASK_KEY
```

Fixed input is canonical by value; generic config paths and direct pending task compute refuse fast kind. Same task/worker/receipt, no separate database; stale/forged result rules retained; absent NumPy gives refusal without completion, exact core replay. Actual no market access, actual fills NOT_APPLICABLE, no real orders, no strategy qualification. General real data fast-screen/Arrow adapter and native precision comparison remain separate future engineering; existing old matched fast performance and stats remain unaffected. No OOS or PRD changes.

## W1-4 independent bounded dispatch (0.4.7)

`worker-batch` drains a bounded page of eligible synthetic fixture tasks through the existing durable task/claim/receipt store, no new scheduler, database or model. A dependency-free core process can evaluate integer fixtures; the separate pinned native environment observes and simulates the two native synthetic controls; the existing NumPy fast environment computes its fixed proxy control. Missing dependency/version is reported and not claimed; already active claims are never automatically reclaimed. Explicitly fenced pure tasks may be claimed under the next generation. The command does not time out, kill or retry another process, and never produces external side effects. A failed compute/commit leaves state for review, not false success. JSON summary is a local diagnostic, not durable attempt history, authority or a service. Fixed bounds: scan up to 64 candidates/page, attempt budget 1–32. Use returned next_cursor as --after (last scanned key, not last committed) to reach later compatible tasks behind a dependency-blocked prefix; new pass starts default cursor, so blocked tasks are not permanently skipped. Hash-key order is deterministic, not chronological or urgency-prioritized. This is bounded skill-free deterministic processing and CLI invocation independent of any Dot model session; no installed OS service or unbounded background operation.

```
core-venv/bin/df-fr worker-batch scratch-tasks.sqlite core-worker --max-tasks 8
native-venv/bin/df-fr worker-batch scratch-tasks.sqlite native-worker --max-tasks 8
fast-venv/bin/df-fr worker-batch scratch-tasks.sqlite fast-worker --max-tasks 8
```

Fresh synthetic test verifies one store with four different adapters: core commits integer and reports three dependency blockers, native commits observation and virtual control and leaves fast blocked, fast completes remaining proxy; next core batch sees no eligible tasks. A competing active claim remains untouched; explicit pure fence enables new generation; max-task budget refused when invalid. A distinct 65 blocked-prefix/eligible-suffix synthetic test validates cursor progress; logging failed compute is a source-only path in this round, not a fault-injection claim. No real strategy eligibility, execution, market requests, automatic worker takeover, long-running daemon or HA. Stage A frozen data, acceptance and schedule unchanged. Formal B still NOT_RUN.

## W2-7 private actual historical development archive (0.4.8)

First data-only actual development adapter after the synthetic workflow. Privately restore the exact previously acquired owner archive `df-fr-fast-matched-cold-warm-private.zip` (SHA-256 `55fbdfd727db75861681a9a6bb6ed72c818651fd28c02f89faa6c8a3fe702acf`) from its authorized recovery record. It contains original non-frozen Jan–Mar 2026 development input; only two pinned **January 2026 USD-M BTCUSDT** minute ZIP members are read, transaction and mark price K lines, 44,640 rows each. No other ZIP members are opened except the fixed manifest metadata. No new download, search, model training, financial execution, or access to independent future windows. Binance Vision CC BY-NC-SA 4.0 attribution and original source permission conditions retained; no publication of raw or derived per-bar values.

```
# Private workspace only, separate immutable development archive DB (not synthetic task store).
core-venv/bin/df-fr historical-import-dev exact-private-development.zip new-private-history.sqlite
core-venv/bin/df-fr historical-inventory new-private-history.sqlite
core-venv/bin/df-fr historical-decision-view new-private-history.sqlite  # refuses historical availability UNKNOWN
```

Validates actual outer/inner byte hashes, manifest, exactly 12 source columns, USD-M ms timestamps, exact Jan interval contiguous, inclusive close→exclusive microseconds, finite decimal OHLC relation, original string values and row ordinal/hash. Mark reference OHLC and auxiliary fields distinct from trade-aggregate candle; **mark auxiliary volume is not traded volume**, no depth/fill/fees inferred. Actual 89,280 source-to-stored exact rows and 44,640 matching times. Original archive received Dec26 2026 but first historical publication time of each record unknown. Stored availability NULL, all decision/qualification requests refuse. Private DB mode0600, no overwrite, no raw CLI output. The internal `read_development_block` is a bounded research-only by-value read, explicitly requires externally recorded verified DB SHA before and after; it returns `decision_eligible=False`, not an observation clock. R1 additionally pins member SHA, source sequence digest and exact origin URL; inventory checks those and emits immutable database SHA. The actual first import was R0; R1 reopens and checks that same database and verifies endpoint reads/refusal, not another full import or old financial experiment. Source-archive/sequence hash and DB pin protect consistency only, not personal identity, data rights, or authentication against a writer who can alter all trusted inputs. Do not route private historical rows into synthetic task/worker, synthetic snapshot, or actual strategy execution. Future market adapters require separate scope, source/license checks and observable timing. Stage A frozen OOS remains untouched, Stage B formal NOT_RUN.

## W3-3 actual private historical catalog status overlay (0.4.9)

Reuses the W3 seven-domain local projection and W2-7 verified historical DB. Existing task/receipt view remains strictly synthetic; optional separately pinned historical DB adds only actual historical **data inventory** (trade and mark rows, window, unknown availability), not new markets, financial decisions or raw values. No Site deployment or changes. Both DBs opened read-only independently, not an atomic cross-DB snapshot; local read timestamps identify their separate reads. Explicit source scope and external known-good private DB SHA are mandatory for the optional view. Lightweight status checks counts/first-last/source metadata relative to the prior complete row audit plus before/after DB pin; no full raw export or repeated archive import/polling.

```
core-venv/bin/df-fr runtime-status synthetic-task-store.sqlite \
  --historical-db verified-private-history.sqlite --historical-db-sha256 KNOWN_VERIFIED_DATABASE_SHA
```

Actual installed integration returned all seven existing domains, private previously acquired January 2026 BTCUSDT USD-M trade and mark 44,640 each, no synthetic tasks, UNKNOWN historical availability and REFUSED_UNKNOWN_AVAILABILITY. Both read-only DB hashes unchanged; missing/wrong pin refused. No raw data, new market requests, real orders or strategy search. Snapshot simple count is not publication-time or actual real market execution proof. Actual Owner Site v6 unchanged; web source binding, runtime service, real-time source and financial qualification still not established. This is source-accurate backend metadata, not live B operation, and does not touch Stage A future OOS.

## W2-8 one fixed historical fast migration (0.5.0)

The `historical-fast-check` entry point migrates **only the original predetermined first effective development candidate** (`index=0`, `trend`, 6-hour lookback, threshold 0.0), already independently used in prior oracle. No grid generation, ranking, search, candidate changes, or OOS. This is an engineering compatibility check, not a new scientific validation. It uses the same exact previously acquired private Jan–Mar 2026 development archive, and December2025 hourly warmup, validates the outer hash, six minute archives, four hourly archives, hourly SQLite source binding, exact 270 funding records, and pinned original private result bytes. It reads only candidate 0 metric values from that pinned reference. No market network or new data download. Common fast vectorized price-proxy recurrence reused from current installed runtime rather than invoking old main/full grid. The prior original independent exact oracle source is DF-FR `research/l1-real-minute-fast-load-20261226/minute-load-oracle.py` at commit `2706e75733602b3f6896c04ca87e594662a5bf45c`, blob `93acb7f615d1cb334b7bdaccfc0107c8adb8812f` (blob, not commit; verify exact full commit via archive evidence). The previously independent exact reference is `f6450db1bbe530d4aab4890c4f83ce6c8c7866f6`.

```
fast-venv/bin/df-fr historical-fast-check exact-private-development.zip
```

Actual 129,600 minute price pairs +270 funding events =129,870 events per fee arm; two fixed fee arms; 2,078 virtual quantity changes, exact counts and both max return/drawdown differences 0 compared to original stored candidate. The archive receipt contains comparison errors and counts only, not private prices, signals or actual candidate return values. Old `minute-load-oracle` full verification is not rerun; this is not a new independent oracle validation. Historical availability remains UNKNOWN, the prior proxy assumed timing is retrospective engineering only, no current causal/economic validity, true fills, actual execution or ESA. Separate from synthetic worker/adapters and historical data inventory. No new strategy search, paid resource, raw data publication, or frozen sample access.


## W1/W3 URA fixed research-reference integration (0.5.1)

The canonical installed application module `df_fr_runtime.ura_reference` adapts the original public URA read-only lookup (source file SHA-256 `db0d5b5fc00d4e4e76d535733bf9b00cad9c38b93c3566c1292a95275694ec94`). The historical standalone script remains intact as evidence, not a second installed runtime. The URA delivery and two additive deltas remain external original files; they are not bundled into the wheel. No extra dependencies, database, service, task admission, strategy admission, remote fetch or real trading were added.

```sh
df-fr ura-reference /path/to/verified-ura X05 --manifest-sha256 d65003a8fe9f47f1d9b10e90997c7695f9c0bdb10edd65dc5a016fcecd318024
df-fr runtime-status /path/to/local-runtime.sqlite --ura-root /path/to/verified-ura --ura-manifest-sha256 d65003a8fe9f47f1d9b10e90997c7695f9c0bdb10edd65dc5a016fcecd318024
```

Both mounted-root and exact pin are explicit. The reviewed current manifest SHA above is a fixed receipt; a later manifest may be explicitly pinned without a runtime upgrade, but the original delivery commit and five base file hashes are immutable anchors. The full manifest and every bounded referenced file are checked before and after constructing each bounded read; the original asset content hash, evidence/experiment references, scope and 118 base and current additive count are validated (maximum 32 one-asset deltas). The reviewed current reference contains 118+2 entries. A query selects one asset or one existing experiment with its referenced assets, never a strategy-search task. Pin mismatch, missing source, invalid reference or modified bytes fail closed. Hash checking is consistency verification, not a signature or trusted authority.

The optional seven-domain projection adds only three counts (118 base assets, two additive assets, ten experiment entries) and a separate research-only/no-ESA field, all attributed to the exact URA manifest and base delivery commit. Existing synthetic RKA registry, counts, task state and formal acceptance remain separate; without URA options the previous projection remains unchanged except the package version. No underlying sources/database are modified by either query. The previously existing historical-development archive overlay remains research-only and UNKNOWN availability; it is not a real-time market or live strategy service. The URA reference is not an ESA or an authority to execute any experiment.


## W2 fixed historical Kraken receive-time capture metadata

`df_fr_runtime.capture_index` is the byte-exact existing independent capture index implementation (SHA-256 `34c1f856e1aa203a7cadcc53fc6c85cc01652faa06661196828528bf79cffe49`). No second implementation, L2 replay, strategy, real network or dependency is introduced. The source is the fixed pre-freeze Stage A Kraken capture, not the current prospective or OOS data. Build is restricted to the already-known source ZIP and member hashes; it never overwrites an existing destination and produces a private metadata-only SQLite index.

```sh
df-fr capture-index-build /path/to/authorized-fixed-capture.zip /path/to/new-private-index.sqlite
df-fr capture-index-asof /path/to/private-index.sqlite CUTOFF_NS --index-sha256 EXACT_PRIVATE_INDEX_SHA256
```

The query uses **recorded local receive nanoseconds** inclusively, keeping source ordinal for tied observations. Venue timestamps are descriptive exact nanosecond metadata, not a substitute for local observed availability. Neither clock synchronization, exchange latency, future freshness, matching queue nor a true fill is proven. The fixed pre-freeze boundary rejects queries at or after 2026-12-27 01:00 UTC. Reading beyond the recorded last message but before that boundary returns the retained prefix with AFTER_CAPTURE, never new data. The explicit index SHA is checked before and after query; it is a consistency pin, not an authenticity or authorization assertion. The source archive/index and row-level metadata remain private; only permitted counts and integrity hashes may be reported. The canonical installed CLI suppresses path-bearing error details. This is not a live Stage B service and does not modify formal acceptance.


## Independent research branch: fixed archived-evidence task adapter (0.5.2 candidate)

This local installable candidate for the independent research branch extends the same persistent task store, worker claim/receipt machinery, bounded worker-batch and seven-domain projection; no new task pool or dependency is introduced. This is **archived evidence recomputation only**. It cannot initiate independent research, search strategies, open market inputs, execute archived Python source, access accounts, request live data or admit an ESA. It is not a change to main, Stage A, formal Stage B acceptance, or a deployment.

Only two explicit selectors are supported, `X06a` and `X01a`. The caller supplies the directory of the respective fixed **public evidence files**, not private raw research data. The source code, freeze and published evidence are byte-pinned before and after capture into an immutable task spec; source code is held as reference text, never imported, evaluated or executed. The X06a check recalculates bounded aggregate contrasts from 32 archived EDGE replica summaries and 128 arm summaries; it does not rerun 61,440 archived attempts. X01a only verifies published arithmetic/interval/disposition on 744 archived historical targets; first historical availability remains UNKNOWN. No new historical reads, market requests or search attempts. The independent expected receipt is derived from immutable previously published totals, not a new independent experiment.

```sh
df-fr research-check-submit /path/to/isolated-research.sqlite /path/to/fixed-public-x06a-evidence X06a fixed-check
df-fr worker-batch /path/to/isolated-research.sqlite research-checker --max-tasks 2
df-fr task-status /path/to/isolated-research.sqlite TASK_KEY
```

Direct freeform task submission/run and research registry admission are refused for this adapter. Claims and results remain scoped to fixed evidence checks; evidence does not set research/prediction/financial qualification and is not automatic URA registration, ESA or authority. Mixed evidence databases label generic task counts/claims rather than pretending every task is synthetic; no-evidence calls retain the old projection scope and labels. Release verification uses the installed offline wheel and only the fixed public evidence packet and already-completed demonstration DB. Optional explicit fixture paths are required in integration tests; no automatic source fetch. Existing A/B/C, model, and account boundaries remain unchanged.

### 0.5.7 bounded mature feedback engineering family (isolated B candidate)

The reviewed data-only catalog adds one explicit synthetic profile, SR02_FEEDBACK_CHECK_01. It reuses the fixed SR02 posterior, floor, reset and proposal-weight formulas (not the original program); two arms differ only in initial prior. Six logical steps, paired priority keys, finite 36-candidate pool, six proposals per arm/step. Only matured observations are scored; receipt binds proposal, synthetic panel digest, logical availability, errors and prior transition. Missing/unmatured observations never score or update. Source is a fixed research-only Git reference, not an executable registry asset. Independent receipt arithmetic checks the schedule and posterior/order from finite stored records without replaying the synthetic DGP; hashes provide local integrity, not author authenticity. Existing task/claim store and catalog CLI reused; no new task pool, strategy search, heldout/OOS, live market/account or capital. This is engineering only, not scientific evidence or a cross-task feedback/production clock validation. Owner v7 fixed 0.5.6 display is not dynamically upgraded.

## 0.5.8 optional ECB historical reference metadata (research branch only)

Reuse fixed public aggregate evidence from ba33ba07574800ae01fe92b8a7938de3bad716b3, as reviewed in 74651e19dc3ad1ad4b6dbdf11731758aedb067a1. The existing installed entry accepts paired optional flags:

    df-fr runtime-status DB --ecb-reference-root FIXED_PUBLIC_METADATA_DIR --ecb-reference-result-sha256 8edd1e824313cb67c7f5a66db212b8649dec43b5d7e2c81eb3fdaa92d8674351

The directory contains only the exact fixed freeze.json, result.json and acquisition-receipt.json. All three pins are checked before and after read. Three distinct information-only source IDs and nine existing-contract rows are appended in resources/market/attention, no other schema or database change. The reference rate is currency per EUR; it is not a tradable market, OHLCV, execution quote or as-of input. Historical first publication and vintage UNKNOWN, retrieval date distinct from original observation/date window and present read time. Quoted raw SHA is from prior evidence, no raw bytes opened. No task/registry/ESA/strategy/search admission, no automatic acquisition, no real execution or deployment. Missing flag, bad pin, incorrect metadata or collision fails closed. Without flags all prior projection logic is unchanged except normal version/read timestamps. Hosted Owner snapshot schema and permissions not changed. Source: ECB statistics; DF-FR derived aggregates, original rates not published.

### 0.5.9 bounded child maturity execution (isolated B candidate)

The fixed continuation family, SR02_FEEDBACK_CONTINUATION_01, captures a completed parent from the same task database and exact previous state fingerprint. At child admission and each child load, the existing transaction verifies the fixed parent receipt, claim, prior snapshot and captured identities. The child adapter remains pure and does not read a store. Only one newly generated declared synthetic panel for parent origin 4 is scored at logical step 6; no previous maturity evidence is replayed. Two arms use original posterior/proposal functions and independent Decimal receipt checks; the next proposals are not evaluated. Other missing/future feedback remains unobserved. Neither logical time nor hashed source panels are real availability or externally authenticated evidence. No new database schema, solver service, registry, strategy qualification, live trading, or Owner Site deployment.
