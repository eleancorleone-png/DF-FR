# ER03 — Economic regime identifiability and dynamic adaptation
2026-12-26. Virtual-only, no PRD change or new gate.
Internal actual reads (targeted excerpts): FSR05 9ca2e3393b98ef33ee5998e3c9811c4db4623876; ER01 8acbc6935dddcb69edae0e5f20af7f4b7bc06702; ER02 c1b15e1eedde08013477981c3d44ff0b68739480; R08 95390f324622fa36d6fb934678eda9836b38c91f; R10 f87b87aef133ea11199f4c6f2a2f7b9381c00b00; R37 131650a91e41342e21e305089eccb302b973f378; R41 23450fdeb729e4412de0ad52afb415c2eff06a22; MRL windows README 203d5eb0357e9e7be0655355151c8aa812c67306, state-match 9d1780f3bc8af701cc602097cb8c33e1e629f95e, ex-post 2f7b2ecdc83dc468c44589180b04330081c9a069. MRL 5904 hourly bars, 96 base +48 exploratory scenarios; at 10bp hold/cash positive 2/8, hold/SMA 1/8, each beats hold 3/8; exposed windows, no new OOS claim. R37/R41 already test causal detection and delay; R10 already proposes cost-aware gating. No prior reruns.
Actual web retrieval: Ang Timmermann https://www.nber.org/papers/w17182 regime-dependent moments; Adams MacKay https://arxiv.org/abs/0710.3742 online run length inference; Garleanu Pedersen https://www.nber.org/papers/w15205 dynamic partial adjustment and signal persistence; https://www.sciencedirect.com/science/article/pii/S0022053116300382 dynamic frictions. Abstracts/excerpts, not full replication. HMM and expert selection inherited R08/R10.
Derivation: symmetric binary Markov state with flip probability q in [0,.5], stationary distribution fair. Two hypothetical experts earn +m if chosen label equals next state, -m otherwise; fixed expert expected zero, switching costs c per label change. At t choose S[t-d], d>=0. Correlation (1-2q)^(d+1), next accuracy (1+correlation)/2, switch probability q, expected net m*(1-2q)^(d+1)-c*q. Break-even c=m*(1-2q)^(d+1)/q for q>0. Current state accuracy can be 100% yet negative net. No actual shorting or market calibration. More informative observations cannot reduce optimal expected utility if free and ignorable, but a forced classifier-to-action rule can lose money. One-step switch from expert 0 to 1 if expected payoff difference > c; reverse if difference < -c. For symmetric payoff and next-state probability p, difference=2m*(2p-1), thresholds .5 +/- c/(4m), only myopic, not global optimum. Finite-horizon Bellman V_t(p,a)=max_b [r(p,b)-c(a,b)+E V_(t+1)(p',b)] under exogenous belief transitions and specified reward/cost; include cash, holdings, risk and coherent ER01/02 execution scenarios in actual research.
Actual JS run:
```js
let seed=20261226;function u(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
for(let q of [.02,.1,.3]){let s=0,states=[];for(let t=0;t<200001;t++){if(u()<q)s=1-s;states.push(s)}for(let delay of [0,1,3]){let n=0,correct=0,sw=0,prev=0;for(let t=4;t<states.length-1;t++){let a=states[t-delay];correct+=a===states[t+1];sw+=a!==prev;prev=a;n++}console.log(q,delay,n,correct/n,sw/n,10*(2*correct/n-1)-20*sw/n,10*(1-2*q)**(delay+1)-20*q)}}
```
Observed q,delay,accuracy,switch rate,net bp,theory bp (rounded):
.02,0,.980150,.019850,9.205984,9.2
.02,1,.961069,.019850,8.824376,8.816
.02,3,.924888,.019850,8.100762,8.093466
.1,0,.900328,.099667,6.013220,6
.1,1,.820831,.099667,4.423288,4.4
.1,3,.706169,.099667,2.130043,2.096
.3,0,.699664,.300341,-2.013540,-2
.3,1,.578682,.300341,-4.433189,-4.4
.3,3,.512615,.300336,-5.754415,-5.744
199996 scored steps per arm, 3 generated paths of 200001 states, shared within q; 9 arms not independent. Initial transient and first switch included. Single PRNG seed, no uncertainty or independent replication. Not fitted HMM/BOCPD or market performance.
Dot optional transfer: use same causal posterior for fixed expert, cash, hard MAP, myopic hysteresis and dynamic challenger; compare on fresh chronological windows with equal capital/risk and coherent cost scenarios; score net incremental utility vs fixed/cash, switch count, delay, calibration and turnover. Freeze on development, paired block uncertainty, no hindsight labels. No need to rerun MRL exposed windows for formal claims. Real calibration and implementation NOT_RUN. No real orders, no new costs or mandatory gates.
