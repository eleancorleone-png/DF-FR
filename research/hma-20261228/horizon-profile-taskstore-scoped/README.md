# HMA scoped temporal profile admission trial

## Evidence and result

A single isolated ordinary CPython 3.12.3 invocation using the installed DF-FR 0.5.14.post4 research candidate passed 17/17 fixed controls. Two distinct research-only profiles on one artificial scalar observation panel selected different actual historical-in-fixture windows (2 vs 4 observations) and different decision schedules (5 vs 3 decisions). Both tasks reached PENDING in a new exclusive TaskStore SQLite database; identical re-submission was idempotent, changed source under the same task key rejected, and read-only reopening matched the exact canonical stored payload. The fresh database hash before/after readback matched. No worker claim, receipt, strategy calculation, market data, trade, or economic result. No old experiment re-run.

The existing runtime sources were not modified, and no database schema was added. Source pins verified before and after are in protocol.json and actual.json. Base fixed source and actual candidate lineage: https://github.com/eleancorleone-png/DF-FR/commit/0750f7c824ca52db31472ef0c85a44385f726d96 (recovered 0.5.14), https://github.com/eleancorleone-png/DF-FR/commit/e40f62703ad7a354598745af6107b5003e24897e (post3 unified), https://github.com/eleancorleone-png/DF-FR/commit/dabd71913d67a68bdb6feb004c642c5002a32ee5 (post4 funnel projection). Existing scalar RunSpec and TaskStore admission are reused; catalog and historical_fast_check inform distinct-clock and point-in-time semantics, but neither is run in this trial. The Qlib scoped parser and feature/label causal separation evidence https://github.com/eleancorleone-png/DF-FR/commit/baa181fe6be2d03cfc9a9f021a2abb302d0b5ec8 informs the distinction without invoking Qlib again.

## Scope

- hma_profile.py is an external research-only compiler, not a new engine or an installed production adapter. It binds canonical profile hash to a candidate identity, and candidate identity plus decision time to the existing run_id/task key. The entire sidecar is reverified against the fixed panel on reopen; existing TaskStore persists and validates the generic RunSpec, not the entire profile sidecar as a native task type. A caller bypassing this adapter does not receive HMA profile assurance.
- The only actually supported input is a finite integer scalar observation window with a continuous UTC epoch grid, not purported OHLC or prices. A strict past [decision-lookback, decision) window excludes observations at or beyond decision, requires complete contiguous grid and valid per-observation availability, and refuses a label or future feature offset. Decision cadence and lookback have actual effect on selection. Future row mutation control leaves the current identity unchanged.
- Label horizon, minimum holding duration, mark cadence and execution cadence are bound declarations, not an evaluated label, actual holding policy, market observation, or simulated execution. The test confirms changing label horizon changes identity even when rows are identical, not economic effects. Exchange session calendars, holidays, cross-market units and real availability are outside support.
- Legacy generic RunSpec remains strict and rejects extra fields; no direct raw strategy admission or qualification is introduced. No real market/account/credential/fee or frozen Stage A sample was accessed. No database or host identity is included. The sidecars contain only fixed artificial rows and derived identities.
- test_hma.py expects the exact pinned installed 0.5.14.post4 sources, a fresh test directory with the frozen files, and a nonexistent hma-control.sqlite. It creates a single exclusive isolated fixture DB and two sidecar files. No tests are rerun during archiving.

## Fixed artifacts

- actual.json: 4715 bytes; SHA-256 c570de26162b8aaad2d4ade98eb69e057f34b1cce015cfb87d2ee31e565ef96d
- actual.stderr: 0 bytes; SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- hma_profile.py: 4134 bytes; SHA-256 589c70e1a86cccada3078288142ab439f50ccd2357201975acee01d4136b436b
- protocol.json: 3095 bytes; SHA-256 ecbbd6b77178020876460d0f6158359a8cde5c6d8a1f38c5e8cc3fa40f4821ac
- sidecar-0.json: 1834 bytes; SHA-256 25cc7fa88b33bf45b67127da1456f0d3f108c2ff624d2307c15609bd7039cc77
- sidecar-1.json: 2013 bytes; SHA-256 4cabe952f57b21c41b5a430126a675be7facb15b9b4f9d02a88ed3d92a25ae18
- test_hma.py: 7174 bytes; SHA-256 faf65df9b5666a73cf2782383a47ddc03ce583ba5a2c9e052d7a6f508e8be1dd

The stderr file is empty. All actual evidence is archived as original bytes. The new research adapter should not be interpreted as formal Stage B startup, financial alpha, a general multi-horizon execution engine, or a new qualification gate.
