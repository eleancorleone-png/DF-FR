# EBR09 SEC published-summary cost benchmark

**PASS_SCOPED_PUBLIC_SUMMARY_ARITHMETIC_ONLY.** The official SEC DERA white paper, [Tick Size Pilot Plan and Market Quality](https://www.sec.gov/files/dera_wp_tick_size-market_quality.pdf) by Hu, Hughes, Ritter, Vegella and Zhang (2018-01-31; [publisher landing](https://www.sec.gov/about/divisions-offices/division-economic-risk-analysis/staff-papers-analyses/dera_wp_tick_size-market_quality)), is the source. The official site records last review 2022-07-21. The study uses Pilot data available in September 2017 and June–September 2016 versus November 2016–February 2017, omitting staggered October implementation. The approximately 2,400 eligible small-cap stocks are split into a control (~1,200) and three treatments (~400 each). [SEC reuse policy](https://www.sec.gov/about/webmaster-frequently-asked-questions) permits reuse of government-created content. Only published aggregate statistics are transcribed here; underlying TAQ, CRSP, MIDAS or SRO records were not downloaded and their source rights are not inferred from the paper. The previously unavailable SEC 2013 source is unchanged and not retried.

## Evidence identity and actual arithmetic

The original public report was already exposed before the local arithmetic source/protocol was fixed, so this is **not blind preregistration**. Physical PDF pages (one-based) 32 (Table 1), 33–34 (Table 2 six cost rows only), 37 (Table 3), and 50 (Table 8) are the source; the printed footer may differ. No separate raw PDF copy was obtained; PDF byte size/hash and transport Last-Modified are unavailable. `published-tables.json` retains source decimal strings, units, coefficient stars and t-statistics, N and R2 where shown. Table 1 has 14 rows, Table 3 seven coefficient/comparison rows, Table 8 four coefficient rows. Table 2 is contextual unadjusted group means, not adjusted regressions. Source column labels and definitions follow §4, Appendix C and table notes. Pilot relative-spread ratios are multiplied by 10,000 to convert to bp; TAQ spread columns already use bp.

One actual stdlib execution after local SHA-256 freeze returned exit 0, 424 mixed structure/Fraction arithmetic checks, zero errors, empty stderr. See `execution-receipt.json`, `protocol.md`, `arithmetic.py`, and complete `actual.json`. This does not independently estimate or reproduce the author's underlying regression, certify transcription against source beyond the recorded review, or provide 424 independent market observations.

## Findings and bounded arithmetic

- Author Table 1 pooled effective-spread medians Pilot 12.4 bp and TAQ 11.07040 bp; different observation/weighting methods, not a merged cost series.
- Table 3 adjusted TAQ effective interaction increases 6.21585, 6.10477, 6.32285 bp; effective minus realized minus price impact residuals +0.01526, −0.02068, +0.02685 bp. Table 1 mean residual −0.00527 bp. Published regressions have different sample counts, and printed rounding exists; do not force identity or extrapolate residual as extra cost. Realized and impact are decomposition components, not added on top of effective spread.
- Table 8 original submitted order size counts, not executed shares. All 18 published interaction coefficients are positive and marked ***. Effective spread increases across six order-size bands span 20–25.8, 18.2–26.7, and 19.5–29.0 bp for G1/G2/G3. These are adjusted increments versus control, not absolute costs.

| Group | Published Table 2 Pilot mean pre / post (bp) | Published Table 2 TAQ mean pre / post (bp) | Hypothetical spread-only roundtrip (bp) |
|---|---|---|---|
| Control | 21.4 / 28.5 | 23.7227 / 24.70861 | not applied |
| G1 | 21.5 / 51.9 | 23.28743 / 30.80371 | 25.9–56.2 |
| G2 | 22.8 / 54.4 | 25.30219 / 32.21013 | 24.1–57.1 |
| G3 | 21.4 / 53.9 | 22.70112 / 29.88792 | 25.4–59.4 |

The last column adds the adjusted size-specific increment extrema to a hypothetical common baseline range taken from the pooled Table 1 Pilot effective-spread interquartile endpoints (5.9–30.4 bp). It is **not an observed counterfactual, confidence interval, measured group cost, or a sum of Table 2 and Table 3/8**. Table 2 unadjusted absolute observations remain separately identified.

The author-defined effective spread is twice a trade-to-midpoint measure. For a symmetric spread-only illustration, one-sided cost is half the quoted effective-spread number; equal notional roundtrip cost is that full number. Erroneously charging that full number for each side doubles modeled friction. Hypothetical additional 5/10 bp per side increases roundtrip gross hurdle by 10/20 bp respectively, while 0 isolates spread, not actual fee-free execution. Commissions, financing, unfilled opportunity costs, execution timing and other costs are unknown. **Actual complete break-even remains UNKNOWN.** No new raw market data, frozen data, financial trades, strategy validation, account interaction, or fees; no claims about DF-FR live cost or qualification.
