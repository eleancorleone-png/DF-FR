# DF-FR AE01 | Strategy ecology and adaptive evolution
2026-12-27. Synthetic research only; not a PRD amendment, a qualification, or a live authorization.

## Evidence and provenance
Recovered original raw.csv (1280 rows), factor.csv (2048 rows), and run.py (original run(1).py). SHA256 of originals matches transfer records. factor.py is reconstructed from prior conversation, not verified against original source bytes, and was deliberately not rerun. Prior batches were not rerun, Stage A frozen samples were not accessed. extension.py was executed with Python 3.12.16; it uses only stdlib and generated 1920 forgetting and 1536 dormancy paths, 6784 total including historical runs (arm-paths, not independent worlds). All records in this directory are synthetic. No account or market data.

Prior historical context: SR04 (c7057eb111f65b75a5287db6e00d41c5256acd65), SR05 (868024f26bd57dfd8f69d394fb1690a7d18ebeb0), previous AE01 derivation. No claim of new full URA reread. Inherited phase 1 combined score and niche differences; phase 2 factorial design isolates score and diversity, but noisy labels are not genuine posterior inference, and random streams differ across visibility conditions. In both, simulation accesses shadow outcome for retained candidates; this assumption is not guaranteed in live markets.

## Previous results (mean synthetic net, not real-world profit)
Phase 1 recent/archive/niche/cash: recurring 413.03/453.95/690.08/0; rare 438.56/517.09/710.98/0; permanent 413.00/236.40/342.59/0; random 205.81/239.83/308.14/0; high cost -394.47/-353.55/-116.31/0.
Phase 2 cells recent unprotected/protected, conditional unprotected/protected:
- recurring visible 450.16/510.92/380.84/665.06; noisy 274.25/312.23/262.95/413.71.
- rare visible 392.33/456.24/470.28/643.19; noisy 253.68/294.93/329.13/422.57.
- permanent visible 422.99/502.87/186.28/284.17; noisy 279.99/315.72/131.94/197.66.
- high cost visible -357.34/-294.86/-426.66/-140.72; noisy -533.25/-493.86/-544.55/-392.38.
Diversity does not guarantee positive economic return. Permanent drift is a counterexample to indefinite conditional memory.

## Model and counterexamples
For constant per-period conditional recurrence hazard p, discount gamma, carrying/opportunity cost c and incremental recoverable benefit G over replacement, V=-c+gamma[pG+(1-p)V]. Hence V=(gamma*p*G-c)/(1-gamma*(1-p)) and retaining is beneficial iff gamma*p*G>c. Assumes stationary hazard and no additional competing uses; if p=0 and c>0, retaining is negative. For time-varying hazard and post-return incremental benefit, V_t=-c_t+gamma[p_t G_t+(1-p_t)V_(t+1)]; with deletion as a zero incremental outside option use max(0,V_t). A return of a regime does not imply G>0: a newly generated candidate can outperform the returning incumbent. Under scarce storage, the slot shadow price belongs in c; do not count it twice. Permanent drift versus sufficiently long dormancy can have identical finite prefixes, so no detector can perfectly distinguish them without additional assumptions.

## New controlled experiments
Forgetting: 5 worlds x 128 paired seeds x 3 arms, 240 epochs each. One scalar score, same feedback and actions, initial zero, threshold .15, switch cost .3. slow EWMA .05, fast .30, adaptive slow plus a fixed two-half mean contrast on last 24 outcomes; when difference >1.5, reset to newest 12 and truncate. All act before observation. This is a handcrafted adaptive reset, NOT ADWIN. In stable and outlier worlds slow is strong; recurring and permanent fast dominates adaptive; gradual adaptive modestly improves slow. Adaptive is a compromise, not universal optimum. Outlier rewards are included in net, and the MSE targets the latent means excluding injected outliers. A 24-point diagnostic buffer adds storage/compute relative to scalar EWMA; feedback and decision budgets equal, but memory is not strictly equal. No model selection on these results; parameters chosen for illustration; no untouched external holdout. The summary reports paired normal approximate 95% intervals (descriptive, unadjusted for multiple comparisons).

Dormancy: 4 worlds x 128 paired seeds x 3 arms. One slot per arm; same gap of 40 periods, five post-gap validation observations and forty subsequent decision periods, shared additive shocks. The old candidate has independent 20-point pre-gap history. Fresh candidate has mean 1. Old candidate has mean 2 (return), -2 (permanent), .3 (weak), or 2 (expensive). Retaining carries .05 per gap period except expensive .9; deletion/new replacement incurs no old storage cost; new proposal is exogenous/free, an explicit simplifying assumption. All arms pay .5 validation cost and use the same decision threshold .2 and .3 switch cost. retain_reset vs delete_new identifies retention package (identity + holding cost); retain_prior vs retain_reset isolates stale evidence reuse (five pseudo-observations). All arms use five fresh samples before any activation. No direct claim about endogenous discovery or real lifecycle requalification. Costs omit variable regeneration cost, latency, risk and financing. Model does not simulate actual hidden regime inference.
Results see extension_summary.csv. Retention delta: return +38.614; permanent -39.626; weak return -34.314; expensive return +4.614. Reuse prior delta conditional on retention: return 0; permanent -1.297; weak +4.345; expensive 0. This isolates prior reuse from candidate preservation. Return can be profitable even when memory contributes nothing; permanently obsolete memory can add loss. High cost in historical batches reversed economic merit; the particular expensive-return setting here still has positive incremental return, not a proof cost never reverses benefit.

## External research and implementation inspection (not installed runtime verification)
- Bifet & Gavalda (2007), Learning from Time-Changing Data with Adaptive Windowing: https://doi.org/10.1137/1.9781611972771.42 — adaptive window lengths and controlled drift detection under assumptions.
- Suárez-Cetrulo et al. (2023), A survey on machine learning for recurring concept drifting data streams: https://doi.org/10.1016/j.eswa.2022.118934 — recurring concepts, model reuse and meta-learning.
- River ADWIN source https://github.com/online-ml/river/blob/main/river/drift/adwin.py — update invokes AdaptiveWindowing backend; delta/clock/min_window_length/grace_period expose detection and resource trade-offs. BSD-3-Clause https://github.com/online-ml/river/blob/main/LICENSE. Source/declared behavior inspected; not pinned or installed, no execution or equivalence claim.
- pyribs GridArchive example and stable docs https://docs.pyribs.org/en/stable/tutorials/qdaif.html — descriptor grid, per-cell elite retention. Candidate implementation for niche archive; no automatic forgetting/qualification or opportunity cost. Documentation inspected, not source pin/runtime integration.
- Gama et al. (2014), A Survey on Concept Drift Adaptation, ACM Computing Surveys 46(4), 44. Distinguishes recurrence, structural change, noise, and bounded resources.
External publications support the problem formulation, not DF-FR profitability. No code borrowed.

## Research handoff to Dot (candidate research assets, not production instructions)
1. Separate candidate identity, stored evidence and current eligibility; dormancy is not trading permission. No presumption dormant candidates resume execution.
2. Use conditional survival/replacement comparisons and explicit storage/validation/opportunity costs in future research; retain no universal threshold beyond model assumptions.
3. Evaluate drift detectors with paired feedback, cost and memory budgets; include stationary, gradual, abrupt, recurring, false-alarm and unknown-context cases.
4. Preserve diversity as an experimentally testable allocation choice, not an absolute retention rule. Cross-reference SR04 friction and SR05/SR06 population resource constraints, not duplicate their optimization.
5. Remaining empirical questions: realistic hidden state inference, full-feedback assumption, calibrated recurrence and replacement value, simultaneous portfolio interaction, independent genuine data validation, fixed-version open-source runtime comparison. No frozen sample access and no real capital needed for initial work.

## Reproduction
Read original raw.csv and factor.csv without rerunning old experiments. Run python extension.py in a separate copy to reproduce new CSVs. SHA256SUMS lists file hashes. Report final scope: bounded synthetic study complete; no production or genuine-market claim.
