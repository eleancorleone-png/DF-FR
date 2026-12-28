# EBR06 / HMA05 / HMA09 — fixed historical monthly factor cadence
Research-only follow-up to [EBR03 actual FEDS 2021](https://github.com/eleancorleone-png/DF-FR/tree/6a53265f7a99c6388276e9fdc28eeef94d8dd105/research/ebr-20261228/ebr03-osap-fed2021/). Existing private exact 2021 Federal Reserve published author long-short factor aggregate; no new GET. Original [publisher paper/metadata](https://www.federalreserve.gov/econres/feds/open-source-cross-sectional-asset-pricing.htm), [dictionary](https://www.federalreserve.gov/econres/feds/files/data-dictionary-feds-2021037.pdf), and [current author documentation](https://huggingface.co/datasets/OpenSourceAP/CrossSection/blob/main/README.md). Only prior fixed BMdec, Mom12m, GP source directions.

Target months 2002-01 to 2019-12 (216) with same 2000–2019 common labels. At each Jan-aligned fixed monthly/quarterly/half-year decision, choose highest strictly positive simple mean of t−14…t−3; skip two completed labels and keep same target between decision points. Cash if none; fixed equal3 and each single factor serve as separate references. Actual historical first-availability/revision remains UNKNOWN; all this history already exposed. This is not independent OOS or a PIT assertion.

| Cadence | Gross mean native | L1 sum incl entry/exit | Target changes inside sample | Conditional 25bps net mean native |
|---|---:|---:|---:|---:|
| monthly | .203708 | 74 | 38 | .118060 |
| quarterly | .199376 | 46 | 22 | .146136 |
| half-year | .139251 | 36 | 17 | .097584 |
| equal3 | .395373 | 2 | 0 | .393058 |
| BMdec | .351947 | 2 | 0 | .349632 |
| Mom12m | .508823 | 2 | 0 | .506508 |
| GP | .325350 | 2 | 0 | .323035 |
| cash | 0 | 0 | 0 | 0 |

Primary 25bps conditional paired calendar-block difference: quarterly minus monthly +.0280755 [−.1485008,+.2148370]; half-year minus monthly −.0204758 [−.4055196,+.3657050]. Both intervals cross zero; no reliable evidence of cadence improvement. At 50bps, monthly/quarterly/half-year .032412/.092895/.055918. Equal3 minus monthly at 25bps +.2749984 [−.3351251,+.9410515]. Static point estimates are higher; not evidence of independent efficacy or statistical superiority. Cash months 3/0/0; counts are calendar target labels, not holding actual assets or transactions. No tuning/selection of best cadence.

**Economic semantics:** Published long-short spread portfolios are not directly purchasable assets. This is arithmetic monthly exposure times author spread in native units, no compound NAV, annualization or real self-financing portfolio replication. Original 2021 dictionary does not expressly specify unit; 0/10/25/50bps converted to 0/.10/.25/.50 native only conditional on current author percent convention applying. L1 is target proxy including start/end cash, not actual traded capital; no within-factor turnover, financing, spread, impact, borrow, fees or execution inference. No orders/real financial permissions/ESA or changed qualification. 

Actual single computation after pre-reported source/protocol SHA; no prior GitHub commit (tool-memory binding). 6/6 synthetic controls; resource wall .956847s CPU .956760 RSS29056KiB. Independent in-memory JS 192 arithmetic checks zero errors, no raw or monthly sequences retained in public archive, therefore not cold verification of block CI or target reconstruction. Original source and data held privately; no experimental rerun for archive.
