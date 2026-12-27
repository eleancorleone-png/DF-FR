# C mock source-receipt to ledger binding

Base evidence: fixed C ledger branch `edfd99095ea63492c8b553a00af9642c924df65c`, prior C common contract and UNKNOWN mock. All are isolated artificial engineering, not an execution adapter. The former ledger's four fixed facts already have exact postings and local rollback. The remaining integration gap is that its standalone entry takes an enumerated label directly: it does not require an independently recorded source confirmation or prove which source fact caused each posting.

## Smallest integration

Copied the fixed prior `mock_contract.py` (SHA dc38474456cebcfca689d707cb08c14c2f8ab23233d5f68ceeab53187798d985), `ledger_mock.py` (82135d92e8257dae48a5e2d10b336a5dd954472da5d930de2b008f6ce727c837) and `ledger_oracle.py` (dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1). The original archive remains unchanged. This independent candidate extends common with only a bound-ledger mock identity/scope and local write permission. Prior marker and old mock identities retain their semantics. The ledger mutation body is extracted to `_apply_in_transaction`, reused by existing standalone entry and the new fixed binding, not copied into a second ledger. The existing exact arithmetic, immutable fixture oracle, tables, balances, and posting logic remain the same.

The new bound identity uses the same ledger tables and a single auxiliary `source_facts` table. It accepts only fixed predeclared artificial source facts. A source record carries a separate scope, event identity, exact target ledger event ID and payload hash, receipt identity, and optional predecessor. Opening confirmation B01 binds L01. The unknown source B02 is recorded as evidence, with no ledger effect. Confirmed mock fact B03 must explicitly resolve B02 and bind the exact same original L02 event. Atomically in one local transaction, it invokes the existing ledger posting function and records one unique source-to-ledger link. Unknown facts remain in the event history; after fixed local confirmation the historical-unknown count stays one but unresolved count becomes zero. This is a synthetic modeled outcome, NOT proof of actual venue acceptance, real order completion, cancellation, or any external receipt authority.

The bound application identity is distinct from the old ledger identity and A/B. The ordinary standalone ledger public functions cannot open it, preventing bypass through those fixture commands. Read-only bound reconciliation uses the existing ledger oracle and a separate fixed literal link/count oracle; each confirmed source must match the immutable linked ledger payload hash, every ledger event has exactly one confirmed source link, and unknown does not link to any ledger event. An inconsistent source hash or missing link means HOLD, no repair, and no further mutation. Both source and ledger writes roll back on a precommit synthetic abort. Exact replay returns no new effect; a new confirmation of the same target is refused. This is local transactional integrity, not real external exactly-once or deployment readiness.

No second order state machine, market/venue identity, real account, credentials, network, external endpoint, or arbitrary event admission. Only artificial unit ledger already proved, no FX or combined cross-unit net result. Existing fixed A/B/C artifacts, Stage A frozen data and original runtime remain untouched.

## Verify actual entry

```sh
python -B test_bound_ledger.py
python -B run_demo.py
```

The first executes 8 new CLI-based tests: unknown/confirmed source gate, atomic precommit rollback, identity conflict/hash/target/duplicate, missing/wrong predecessor, source tamper, link gap, concurrent duplicate confirmations, and old-entry bound-identity denial. Only a fresh old-format opening transition runs for minimal compatibility; the earlier four-event ledger suite and two old mock suites are not rerun. The second executes one bounded newly created artificial demo DB via the actual fixed CLI. It refuses overwrite. Expected after opening: 1 source + 1 ledger event / 6 postings. After UNKNOWN: 2 source facts, still 1 ledger event / 6 postings, unchanged balances. After fixed confirmation: 3 source facts, 2 confirmed links, 2 ledger events / 12 postings, individual unit balances zero, historical unknown one, unresolved zero. Duplicate confirmation does not change the DB bytes.

Actual test log and aggregate demo receipt are retained. Publish only permitted artificial aggregates, source and hash evidence; the new local synthetic demo DB is retained for verification, not necessary to publish. Current evidence does not establish actual market response, exchange state, financial exposure, business continuity, production authorization or formal C acceptance.
