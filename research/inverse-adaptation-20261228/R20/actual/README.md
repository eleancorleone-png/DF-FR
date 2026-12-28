# R20 fixed annual risk-budget transfer: actual result

The pre-score study was frozen at `001326e8f694f825733fdf247eb5f07a10f80da1`; source qualification and exact parser at `16903dbad8c70bfc24ce5f7c70b29bfe7716f179`. The single actual original-host wrapper completed with exit 0 in 0.104917525 seconds, zero stderr, and all five source/code/protocol hashes identical before and after. No source GET, dependency install, or repeated score.

All 35 annual evaluation periods (1991–2025) complete, with each estimated covariance using 15 annual observations t−16 through t−2. All covariance inputs met the fixed SPD contract; ERC reached relative normalized risk contribution residual ≤1e−9 (actual maximum 9.9462355e−10, maximum 29 coordinate sweeps). This establishes numerical feasibility, not better economic performance.

| 25bp hypothetical cost | Equal | IVOL | ERC |
|---|---:|---:|---:|
| Annual net log mean | 8.0379% | 7.7427% | 7.7576% |
| Annual net sample volatility | 8.6569% | 8.4040% | 8.3900% |
| Annual close net drawdown | −11.8032% | −13.1632% | −14.8714% |
| Annual target-drift L1 | 0.11395 | 0.12543 | 0.13790 |

Primary ERC minus IVOL annual net log increment **+1.4861bp**, below the preregistered +50bp materiality threshold; descriptive paired circular-block interval **[−33.3036, +37.3331]bp** crosses zero. Gross log increment +1.7981bp, fee log difference −0.3120bp. IVOL and ERC net increments relative to equal are −29.5161bp and −28.0300bp, respectively; both intervals cross zero. Result: **NOT_SUPPORTED_SCOPED_DESCRIPTIVE**.

Ex ante ERC estimated normalized risk contributions are one third each within tolerance. Historical realized contribution shares (covariance of each gross sleeve contribution with gross portfolio return divided by gross return variance) are: ERC 35.01% / 31.81% / 33.18%; IVOL 33.96% / 30.86% / 35.18%; equal 40.14% / 13.39% / 46.46%. This descriptive attribution is not ex ante equality or risk equivalence; lower volatility is not a guarantee of economic value, and ERC's annual-close drawdown and turnover are higher in this fixed sample. No policy or cost selected retrospectively.

Source: [Aswath Damodaran annual return table](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html), [research-use guide](https://pages.stern.nyu.edu/adamodar/New_Home_Page/guide.html). Stock total return including dividends, 10-year government bond reference annual return, and the unresolved Gold* annual price-return proxy only. Exact underlying definitions/rights, original publication/revisions, gold storage, actual fee and execution unknown. No raw or annual paths are redistributed. Method transfer uses the [Maillard–Roncalli–Teiletche equal risk contribution formulation](https://doi.org/10.3905/jpm.2010.36.4.060), not their original data/frequency. No genuine OOS, strategy qualification, actual account, funds or orders. Independent cold review is separate from this primary evidence.
