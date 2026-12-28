# R19 | Within-slate grammar-factor matched readback

One actual run of the fixed pre-score source `8ebb1bfc8161e668ccf73dbd8de13da3784ae8ad`, 498 ms (fixed archive read 9,338 ms), verified 42/42 source SHA-256 and 40/40 R16 pair blobs. All 20 markets, 640 slates, 30,720 previously archived candidate/diagnosis pairs; no new score, model execution, market request or strategy selection. Each comparison pair comprises two offered distinct development paths in the same market, lineage and arm holding four other grammar factors fixed. Missing comparison variants are not zero; no retrieval of deduplicated or unoffered candidates.

Differences below are exact archived score target minus reference, summarized as monthly net log-growth score ×10,000 (bp), using the predeclared pair mean within eligible slate, then mean over eligible lineages inside market, then equally weighted eligible markets. All 20 markets have eligible pairs in both arms and exact common intersections; 320 slates per arm or intersection. Both directions and exact zero ties are separately counted. See result.json for exact fractions, pooled counts/means, per-market averages and eligible-slate counts.

| Contrast and arm | Pairs | Eligible slates | Development difference bp | Evaluation difference bp | Ordering reversal | Neither evaluation-positive |
|---|---:|---:|---:|---:|---:|---:|
| sign -1 minus +1, Random | 952 | 310 | -4.543 | +5.376 | 552 / 952 | 881 / 952 |
| sign -1 minus +1, Cover | 1230 | 318 | -7.868 | +7.737 | 837 / 1230 | 1086 / 1230 |
| sign -1 minus +1, exact common | 458 | 248 | -3.205 | +5.747 | 275 / 458 | 408 / 458 |
| floor 0 minus .5, Random | 966 | 312 | -4.738 | +2.939 | 663 / 966 | 909 / 966 |
| floor 0 minus .5, Cover | 1313 | 319 | -5.256 | +3.366 | 881 / 1313 | 1133 / 1313 |
| floor 0 minus .5, exact common | 442 | 250 | -5.663 | +3.248 | 318 / 442 | 411 / 442 |

Exact common pairs require the same two rule IDs, both development/evaluation path hash prefixes and exact archived decimal scores in Random and Cover at the same market and lineage; these are overlapping observations, not independent replications or a third sampled arm. The reversal is present even with other grammar factors fixed, but the large majority of pairs have neither candidate evaluation-positive (sign ~88–93%, floor ~86–94%). It diagnoses prediction/selection mismatch, not a recoverable positive return, nor a causal or risk-equivalent contrast.

R15 historical return scores use already-exposed FX price proxies and assumed 25bp target-variation fees, absent true executable spreads/financing/cash rates; the evaluation period 2011–2025 is explicitly exposed history, not prospective independent OOS. Same rule structure does not prove economic exposure equality or real-world mechanism. No p-value, causal inference, reversal/replacement recommendation, real trade or formal qualification. No further analysis of this old pool absent materially new evidence.
