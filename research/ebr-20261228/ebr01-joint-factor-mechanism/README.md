# EBR01/04 — joint predictor marginal contribution (clean-room, research only)

An independently authored minimal comparator of the mathematical suppressor mechanism motivated by [AlphaGen paper](https://arxiv.org/html/2306.12964), [AlphaForge paper](https://arxiv.org/html/2406.18394), and [HARLA paper](https://journal.hep.com.cn/fcs/EN/10.1007/s11704-025-41061-5). No external code was copied or executed. No market data, real funds, account, API, or frozen sample used. This is not a reproduction of the published systems or a strategy sleeve allocation experiment.

The actual 12-seed × 3-world program shares 8 pair fits and 8 development pair scores per replicate. Each arm changes only selection policy; this does not imply equal CPU. Ridge and weight cap are common. Candidate slot 0 is independently noise alone but jointly cancels anchor noise in the constructed aligned population. Separate synthetic test phase; the object is generated in-memory before selection and choices use only fit/dev, with no physical holdout custody claim.

| World | standalone vs marginal test MSE improvement | paired 95% t interval | Interpretation |
|---|---:|---|---|
| SUPPRESSOR | +0.2115630577 | [0.2036732198, 0.2194528956] | Meets preset lower bound .01 |
| MISMATCH | −0.0711252994 | [−0.0864538026, −0.0557967963] | Direction reverses |
| NULL | −0.0003229972 | [−0.0008603107, 0.0002143163] | No reliable improvement |

SUPPRESSOR: marginal selected slot0 12/12, other arms 0/12; MSE .318136 vs .529699, IC .735948 vs .219479, RIC .698961 vs .204138. The artificial long/cash top3 proxy at identical 5bps L1 costs, including entry and liquidation, gives mean net +.166608 vs +.014794 and turnover 91 vs 88.56 per 60 abstract periods. This is not execution evidence; label periods are artificial. MISMATCH: same marginal choice 12/12 but all arms net negative. NULL: all arms net negative. Cash0 is an independent reference, not a predictive eligibility threshold.

The comparison supports identifying an intentionally planted suppressor by joint prediction error; does not establish real economic alpha. High marginal predictive contribution can fail after mechanism change. Correlation filter uses absolute mean daily correlation (not mean absolute). No claims of external original implementation fidelity, production readiness, independent real out-of-sample efficacy or formal ESA.

Artifacts: trial.py and protocol.json retain exact pre-run hashed text; initial lock was a tool-memory hash reported to root, not a GitHub preregistration. result.json retains all 36 replicate summaries (merged tool-stream JSON extracted and LF restored). receipt.json records actual main run and controls. audit.cjs preserves actual independent V8 arithmetic body with standalone file-reader wrapper; original run was in-memory, 477/477 checks, no DGP rerun. Per-date original stochastic values and position traces not retained, so raw outcomes not cold-reconstructed. No experiment repeated for this archive.
