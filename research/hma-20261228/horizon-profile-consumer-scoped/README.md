# HMA scoped actual receipt consumption and label maturity

## Actual classification

One isolated ordinary CPython 3.12.3 execution with the existing installed DF-FR 0.5.14.post4 research candidate passed 15/15 fixed controls. The two new artificial-only windows were [19,29] and [17,11,19,29], with the existing generic integer fixture engine computing sum/count 48/2 and 76/4. These are data-processing contract outputs, not a financial forecasting model, strategy, market test, alpha or return. The original TaskStore worker actually claimed generation 1 and committed each task, with 2 completed tasks, 2 receipts, 2 committed claims and no extra compute on replay. Read-only reopening and canonical identity checks passed. This archive contains actual committed receipts and external diagnostic evidence, not the private isolated database.

The separate offline label panel was used only after both worker commits; the feature compiler/worker did not receive it. Artificial evaluation times, not actual live clocks: the 2h target 08:00 was available at 08:02, and the 4h target 10:00 at 10:05. With predeclared labels 31 and 23, the exact scalar absolute errors were 7 and 4. Before maturity, before availability, wrong source hash, wrong role and unknown availability all rejected. These label results are external read-only diagnostics bound to source/receipt/profile IDs, not native TaskStore strategy results. The fixed protocol contains the synthetic label fixture from the start; no separate cryptographic custody or financial validation is asserted.

Actual DB SHA-256 d788d73dccb0a58487b7838932b075456d44eed35d6c3d4fdf685bb75e91da6b was identical before/after diagnostic, readback, and replay. Runtime source hashes verified before/after are retained in protocol.json and actual.json. The original two PENDING tasks from the scoped admission-only trial were not touched. No original core/package/database schema modification, Stage A frozen input, real data, account, credentials, funds, model/strategy search, order or fee; no holding/mark/execution simulation. No private paths or host identity included.

## Reuse and limits

- hma_profile.py is byte-identical to the previously fixed admission compiler (commit 19084adb004355781c647c9d3ed46b0f1c80e500). It creates an external profile sidecar and a normal existing RunSpec, not a new runtime family.
- hma_consumer.py verifies the profile sidecar, original selected source hash and stored spec before claim, then consumes only a verified completed actual worker receipt. The existing TaskStore and worker retain the original generic fixture oracle. No new scheduler or database.
- The actual worker receipt is the preexisting count/sum/min/max generic synthetic receipt. Exact scalar mean is derived externally from the persisted count and sum. Label source and maturity checks also occur externally. Generic TaskStore itself does not bind native profile semantics or labels; an arbitrary caller bypassing the adapter has no HMA assurance.
- Different actual lookback windows were applied to the same hand-written scalar fixture. Decision cadence, label horizon, holding, mark/execution cadence remain bound declarations in profile identity; this trial uses one common decision time and actually checks different horizon targets. Only the prior scoped admission proof computed the different decision schedules. No real calendar, cross-frequency market data, persistent portfolio holding, price or execution fidelity is established.
- The protocol and new code were hash-frozen before the one actual run. The test script expects a fresh test directory, exact source-pinned installed post4 package, and no pre-existing hma-consume.sqlite. No old experiments rerun, and no new runtime installed. The actual stdout is saved in actual.json without alteration; stderr is empty.

## Fixed artifacts

- actual.json: 16275 bytes; SHA-256 97083bc5839cdbd5fc6dd90404a9fb286039fa1a5ff3426ed90fc6b8dee3d473
- actual.stderr: 0 bytes; SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- hma_consumer.py: 3746 bytes; SHA-256 67dcc3036f039f07fc3b7f114a3f8c6350deefa75a616e013a8d03885f4c3e71
- hma_profile.py: 4134 bytes; SHA-256 589c70e1a86cccada3078288142ab439f50ccd2357201975acee01d4136b436b
- protocol.json: 3649 bytes; SHA-256 45d57f10254efa571a657717fb32077f2438c8df29e80ee4a1069e281ee95b6e
- sidecar-0.json: 1834 bytes; SHA-256 39c228449be09cd09d9dbdaff6bb83ac50ef7f39de4abe8f9d2c8527da2e8c91
- sidecar-1.json: 2015 bytes; SHA-256 1e27fbe8c9460854471ee120038b0356b63d27cbca66e36554b030a8ff4b6c67
- test_consume.py: 7819 bytes; SHA-256 dc63a65f21463394067b1cbd3d07070831898f3072b3aec48cbe7c27c5aa7547

This is a bounded engineering result demonstrating actual consumption of research observations and independent label-maturity semantics. It neither qualifies strategies nor demonstrates Stage B production operation.
