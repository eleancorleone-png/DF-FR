# EBR11/HMA07 — historical selection stability of the fixed 2021 public author factor family

Reuse the exact private [EBR03 FEDS 2021 publication source and provenance](https://github.com/eleancorleone-png/DF-FR/tree/6a53265f7a99c6388276e9fdc28eeef94d8dd105/research/ebr-20261228/ebr03-osap-fed2021/). Protocol and source fixed at [53f91aa](https://github.com/eleancorleone-png/DF-FR/tree/53f91aa6850c1c84c888b7a9051490c6483a2b8a/research/hma-20261228/ebr11-fed2021-selection/) before any controls or main data reads. No new GET, no raw monthly values, no individual names or selected identities, no frozen data or real execution.

All 205 original signed columns considered, 192 complete with positive development variance; 13 excluded for missing, development missing cells 272, later 861. No inferred author clear/likely classifications. Both 120-month windows already exposed: 2000–2009 development, 2010–2019 descriptive follow-up. Completeness filter uses later missingness metadata and therefore not a prospective selection universe. All eligible later factor means: 141 gross positive, 77 above conditional 25bp cutoff. Joint month-vector circular 12-month centered block bootstrap, 2000 draws; fixed original sample SE normalization, one-sided empirical 95th maxT critical 3.7783713. This is a model-dependent descriptive calibration, not an exact FWER guarantee, HAC test, or evidence of actual independent alpha.

| dev deduction (native) | method | selected | selected later gross positive | selected later >.25 | unselected later gross positive | unselected later >.25 |
|---|---|---:|---:|---:|---:|---:|
| 0 | Positive mean | 176 | 130 | 73 | 11 | 4 |
| 0 | Naive t>1.96 | 54 | 43 | 26 | 98 | 51 |
| 0 | Block maxT | 12 | 11 | 7 | 130 | 70 |
| .25 | Positive mean | 144 | 111 | 64 | 30 | 13 |
| .25 | Naive t>1.96 | 26 | 21 | 13 | 120 | 64 |
| .25 | Block maxT | 5 | 4 | 3 | 137 | 74 |

Stricter selection reduces candidate count and increases gross positive follow-up fraction in this exposed sample, but more unselected factors have positive follow-up means. No true false rejection, false discovery or missed alpha ascertainable. Selection strictness reflects a coverage/uncertainty tradeoff; no qualification changes supported. No financial instrument, real funding, borrowing, turnover, execution cost or trade evidence; .25 native is only conditional equivalent to 25bps if 2021 source's undocumented exact unit matches current author percent convention. Published long-short portfolio spreads are not executable sleeve returns. First market availability/revisions UNKNOWN. Not independent OOS or trading efficacy.

Actual one main invocation after 4/4 artificial controls; wall .562729s CPU .562533s RSS31104KiB. Separate independent V8 aggregate checks 461/461 on original aggregate output (no raw rerun), including original column-name uniqueness. Public result redacts all names with ordinal labels; numerical aggregate values preserved. audit.cjs is the corresponding public ordinal arithmetic wrapper, not separately executed CLI; cannot cold reconstruct bootstrap maxT or individual factor means without private raw data. No factor list/selected identity/return sequence published.
