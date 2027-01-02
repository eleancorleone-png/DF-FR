# UM R3 ROC period-prior seed supply — R1

**GO_SOURCE_ONLY**. This narrowly extends signed strategy intent generation with explicitly opted-in `MATCHED_FREE` and `R3_ROC_SEEDED` groups; the existing `ORIGINAL` path remains the comparison control.

The pinned R3 indicator bank contributes the ROC periods 5, 10 and 20 only. These were originally implemented as TA ROCIndicator percentage divided by 100. The current native signed UM strategy rule uses its own ±10 bp deadzone and direction/exposure semantics, not the full R3 indicator implementation or established economic efficacy.

Both comparison groups wait for 23 contiguous causal closed bars (maximum lookback 20 plus three common prefixes), then generate at equal cadence and equal attempt budgets. Three known causal target prefixes are used for behavior deduplication. The supplied author control uses a 29-row synthetic fixture and checks original-path equivalence, the matched 5/10/20 seed periods, equal attempts, no premature warmup, duplicate behavior handling and gap rejection. Independent review compared the exact pinned source and confirmed the limited period-prior semantics; the author fixture was not unnecessarily rerun.

No real data, actual requests, actual fills or economic evaluations are claimed. This is for a future longer, separately admitted shared-source cohort only; it does not modify the completed short A cohort. Nothing here demonstrates financial efficacy, net profitability or trading qualification.

Fixed source SHA-256:
- `controls.py`: `5e58dd10a3248950aad67fd792867fdec712b541a8af524ad20e2db290404282`
- `engine.py`: `50b629ce384b45a5d09aa006058c96b1c54ccbf256b7ae57fd289c87354bb5aa`
- `intent.py`: `d63e259c58c25153dccee9f1a7fde536e6a7b2a925d4dc74e5d3215e66579cbd`
