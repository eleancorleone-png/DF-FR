# Paired shadow economic reference measurement

Fixed R2 isolated synthetic proof on native D-backed WSL storage (not production, not market execution).

- `paired.py`: SHA256 cd58b205b39c3901196ece2a2bbd51b3df68c2ad50258fef5eeea535243b4438.
- `controls.py`: SHA256 121b658a7dd3c1af37cda5c481b5cf5cfe5140bd4dfce37fb8799270c03767a3.
- `technical.json`: SHA256 5e80a7f1d36730ea073d890d9c9a6ce18714c0bdb81e0cf9ee46ec9cd6bb0feb.
- Exact shared Faber economic step pinned by code (same cost definition, risk cap, one source/session and cadence).
- 196 checks passed. Prior 19-step synthetic V3 fixture: 17 complete paired intervals across five arms, 19 native SQLite process-close/readback checkpoints and transaction abort control. Missing fixed candidate remains UNKNOWN; pairwise results for independent controls stay valid. Explicit split draft/witness exercises empty plans and rejects unwitnessed, duplicate, forged-ID and late clocks.
- The five arms are adaptive, one fixed candidate identity selected deterministically at the first prelock, static constant target weight rebalancing **not buy-and-hold**, deterministic random selection from known current candidates plus cash, and cash. The adaptive and random arms share the prelocked candidate pool; this is not a separate equal-budget generation experiment. Equal risk cap does not imply equal realized exposure.
- Legacy output name `mean_target_risk` denotes average target **exposure weight**, not a statistical risk estimate. Drawdown is period-end reference drawdown, not an intraperiod risk estimate. L1 turnover counts absolute weight changes on both legs; no annualization. Fee is the existing reference cost multiplier, not live commission, funding, spread or fill evidence.
- Joint reporting uses only a complete contiguous common prefix; each pair also has its own contiguous paired prefix. No cross-market or cross-session pooling. Constant-size accumulators, actual per-interval receipts are returned for the caller to store in the existing transaction.
- For live integration the calling writer must prepare the lock before the source commit, bind the actual previous writer witness before first-next receive, settle only after the later reference end, and persist actual returned receipts; the module cannot establish upstream authority or durable receipt by itself. `lock` convenience is synthetic-only.
- No real orders, external market requests, actual market values, private IDs or economic results exported. Local synthetic report is not qualification or economic evidence.
