# Stage C artificial multi-unit ledger contract (mock only)

Scope: Owner-authorized isolated no-funds engineering. Not a venue adapter, financial ledger for real accounts, an order engine, real risk/margin, GAAP/IFRS implementation, real fee model or real capital permission.

## Evidence and reuse

Actually read fixed C common contract at `6040af6d786b3d99239446c6005d315ac7a017ce` (mock_contract git blob be44c6320ae87864a2c5b6874dd218726b2aba06, source SHA-256 d3b7a5f14273b1dd7354c4310cbd7c2b2c2708bd3555c001f53fb19ca86fc552), C UNKNOWN `0a0aeaef162be373eac7301daa4a9ba1556ac0b8` (source blob 65e3041866ba438d25e744fdc4c4f473efbf18cf), and A/B virtual ledger projection blob 8b6af8b3bcdaef455ef3784b2f8ce051f16d6eaa, FR032 native fixture source blob 6a86b2648ccb1b4ce0faba840a47bee39e1a8849 at e3e6189 if further context needed. FR032 has an actual synthetic cash/lot/fee oracle, and C UNKNOWN exact coupon reserve/release, but neither qualifies general multi-unit balancing or append-only reversal. No complete earlier experiment repeated.

This isolated candidate contains a narrow evolution of the existing common module (four identity/scope/write-policy changes plus docstring) and reuses its canonical/hash, integer guard, exact receipt identity, prefix audit and SQLite transaction. The two old archived C identities remain read-only; the marker identity remains usable. Only a new explicitly named ledger fixture application identity permits new local ledger writes. All original files and prior evidence remain untouched. Reuse rather than introduce another execution state machine.

## Contract and invariant

Only three **fictional** units, COUPON scale 3, PAPER scale 2, STAMP scale 4. Decimal inputs are nonnegative finite ASCII decimal text (no floats, scientific notation, invalid unit or overprecision); Decimal integer-ratio conversion guarantees exact grid membership without depending on ambient context rounding. Positive magnitudes must fit signed-64 integral bounds; posting side carries sign, accumulated balances also have explicit integral bounds. Each unit balances independently to zero. No combined cross-unit sum, FX conversion, actual valuation or money amount is computed. The four mock ledger buckets are origin (signed synthetic contra), wallet, storage and fee-sink (nonnegative). Credit/debit here defines signed artificial bookkeeping movement only, not real accounting conventions.

Fixed labels append four new synthetic facts: opening, artificial allocation plus third-unit fee, exact additive reverse referring to L02, then replacement artificial allocation. Correction reverses each prior posting in its own unit; same original event remains immutable, reversal link is unique and stored. Wrong original type, wrong sign/quantity, same event ID different payload, second reversal, wrong ordering, incorrect scope or negative resulting non-contra balance fail closed. Common transaction commits all events/postings/balance projection, or rolls all back. Read-only exact-prefix audit checks every event, posting, balance, reversal link and foreign key against separately written literal expectations, and reports HOLD rather than repairing a corrupt store. No arbitrary command router or supplied financial event API is exposed; only fixed fixture labels and pure validation helpers.

## Actual new tests and reproduction

```sh
DF_FR_C_COMMON_ROOT=/explicit/path/to/fixed/prior/common-contract python -B test_ledger_contract.py
python -B run_demo.py
```

The explicit common root is only needed for one prior-marker compatibility check (no automatic fetch; absent fixture skip). The old marker is loaded only after exact source pins and tested on a fresh temporary mock database; no original DB modification. `run_demo.py` writes an independent new local artificial fixture DB and refuses overwrite.

Actual 10 tests pass. Independent Fraction parses all 24 source posting strings and matches literal postings and cumulative per-unit expected balances. The new actual demo persisted four events, 24 posting rows, exact per-unit balance zero for all three units, one recorded reversal link L03→L02 and unmodified L02 payload hash; repeated same reversal no effect, distinct second reversal and wrong target/inverse refused. Additional tests reject cross-unit pseudo-balancing, identity mismatch, negative/over-grid/overflow, incomplete order, coherent conflict, out-of-order application; transaction-local abort rolls back completely; altered copy reconciles HOLD without mutation. This is a finite new mock; existing A/B, C old 11+11 and previous common 7-test suites not re-run.

Public artifacts may include code, fixed synthetic demo summaries, test log and hashes. Local demo DB is test-only and need not be published. No account/venue semantic claim, external network, actual transaction, production service, exposure/asset management qualification, formal Stage C acceptance, paid resources or frozen OOS access.
