# US Treasury bill contractual cash-flow study (H7 / HMA)
**Research-only, bounded economic semantics.** Pre-registered source and protocol fixed at `19ceb79f05cab0230cc2a0091e914f724dd39ee5` before controls and data acquisition, not changed here.

Official source: U.S. Department of the Treasury, Fiscal Service, [Treasury Securities Auctions Data](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/treasury-securities-auctions-data). Government source, [TreasuryDirect terms](https://treasurydirect.gov/legal-information/terms/) allow personal noncommercial research; third-party/IP protections remain. Only independent mathematical summaries and identity/hash metadata here, not original source observations; no endorsement. See [bills](https://treasurydirect.gov/marketable-securities/treasury-bills/), [auction mechanics](https://treasurydirect.gov/auctions/how-auctions-work/) and [31 CFR Part 356 Appendix B](https://www.govinfo.gov/content/pkg/CFR-2025-title31-vol2/xhtml/CFR-2025-title31-vol2-part356.html).

Actual independent study: an earlier empty schema-only query returned zero observations. Four artificial controls passed. Exactly one subsequent restricted official data GET HTTP200, 445840 bytes, SHA256 `03b7c848335f068683ec3c8971cd57f09c8a79260fefbcd11264b122f2c0d860`, 1 page / 1263 Bill rows, 418 target rows and 845 other rows; no retries or redirects. Source processed privately in process memory and **not persisted** due read-only host; no CUSIP/row was delivered to conversation or repository. No reGET or main rerun. The returned source hash and row-level arithmetic are execution evidence, not a second independent raw-row rehash/reconstruction.

| Scope | 13-week | 26-week |
|---|---:|---:|
| Target rows | 209 | 209 |
| Actual days range | 90–92 | 181–183 |
| Price checks (6-decimal contract pricing) | 209 | 209 |
| Investment rate checks | 208 | 208 |
| Feb29 issue investment rate UNKNOWN (price still checked) | 1 | 1 |
| Reopening count | 209 | 52 |
| Mean holding fraction | 0.007786938 | 0.016063393 |
| Mean simple annual percentage (non-Feb29) | 3.11608 | 3.214923 |

All 418 price reconstructions exact; 416/416 checked quoted investment rates pass, maximum error below 0.001 percentage points. Five 26-week observations require Appendix B longer-than-half-year expression. Same issue date comparison n=208, 26−13 mean simple annual difference +0.098840532 percentage points, 142 positive / 66 negative; this is a paired description of published contractual cashflows, not excess return, alpha or a causal trade. Explicit contractual face redemption, paid price and actual holding days differ from discount face/360 and investment-rate conventions. Record-date labels are not first observable time. Auction price is set after bidding, not a known price at auction decision; no evidence of actual award, ability to execute at this price, secondary market valuation, reinvestment or funding/taxes/cost. No true futures carry, strategy eligibility, ESA, accounts, orders or real funds. SEC-value and actual futures-carry data access remain unresolved. This is a narrow cash/cash-flow baseline, not a discovered strategy.

Independent aggregate arithmetic 130/130 passed, covering counts, partitions, min/max, weighted years and check totals. Equivalent CLI replay source provided for published summary only; original V8 audit ran in memory. Raw observations absent, so a later cold audit cannot reverify original rows or source bytes and must not fetch them again. The protocol and original execution source are the two pre-fixed files. `result.json` retains the execution output text with terminal LF; `execution-receipt.json` records actual run, schema-only versus real GET and audit limitations.
