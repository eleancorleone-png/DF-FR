# Stage C pooled attribution R1 independent cold review

Verdict: GO_SCOPED_SYNTHETIC. Actual qualification NOT_RUN. No actual venues, account credentials, orders, funds, external dispatch, deployment, B changes, or publication.

Independent Linux D-backed execution used fresh local synthetic cases and the unchanged pinned previous cold fixture. 163 principal CLI invocations, plus independent staged ZIP/DB process-exit hooks and orphan-receipt controls. The old R0 evidence and archives remained unchanged. All 20 candidate source manifest hashes and the reconstructed portable ZIP matched.

- R0 prepared-then-paused reservation 52, no send attempts: still HOLD. R1 replay of a fresh copy of that exact SQLite state: precommit72 preserves reservation; postcommit71 commits the explicit local abandonment and releases reservation to 0. Original facts, events, postings and balances are unchanged; replay does not append, and paused admission is still HOLD.
- Committed send/cancel attempts with missing local receipts: no resend, no abandonment and reservation 52 remains. Unexpected orphan receipt blocks abandonment and is preserved.
- Four actual simultaneous CLI send/abandon pairs: exactly one wins under writer lock; send won three, abandonment one. Exactly one authority fact in each case, reservation agrees with winner.
- Prior multi-version partial-fill attribution and literal ledger checks remain valid: cash945, holding2, fee5. Conflicting report case cash924, holding3, fee1. Missing receipt case cash1000, holding0, fee0, reserved52.
- Actual R0 hard process exits left incomplete named ZIP/DB, whereas R1 left no named artifact. Same-name retry possible for unpublished artifacts; after link publication, a new process recovered exact initialized state. Rebuilding produced the pinned portable archive SHA256 56ef567f1f261ac7eaf0b7d457cb65ec64b47c7fb797bdc6840b09fa28a3baf8.
- Existing economic attribution, event ledger and provider/decoder/preflight bytes are unchanged from R0. Prepared abandonment is bound to the exact original preparation in the source journal, with no historical economic erasure.

Limitations: synthetic local provider, trusted writer directory, tested process exits, not actual exchange receipt authenticity, power-loss recovery, live eligibility, or production execution readiness. Neither absent venue receipt nor mere local missing file is treated as proof of no dispatch once authority contains an attempt.

