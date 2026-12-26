# TR06 cost decomposition
2026-12-26. Fixed reads TR01 87fbbe1f09b9073158f0399fc70afff05def3dcd, TR02 1e195094091d88b1685c24b08b81c8b53a2b48fe, TR03 f5003576d8018bbdb841e039d1a4f77191691c7a, TR05 7b70033476284ecc448c6f3278aac790b52fdae1, PL05 cd7d6333904aee057f3ab31a67c55d7fe3d0771b, native book 8adea3fc2ee7fa963bc2d898560ea0f475b37e6c. TR04 recovered via commit search and full diff 7ffdb6aa915a374a54964f6c2a1c7773a3e113ff; low shortfall with incomplete execution not capacity evidence. R/FSR not reread. Sources https://caceis.cld.bz/Transaction-Cost-Analysis-A-Z/30/ ; https://nautilustrader.io/docs/latest/concepts/instruments/ ; https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/accounts-and-margin.md . Fixed rc11 fee.rs blob 8ea9c80b545322f013a6fdb7cd550f71832cc34d confirms get_commission and Fixed/MakerTaker/PerContract dispatch; exchange.rs ae38046dd707c72c596bc3c4cc3b9074629ff623 passes fee model. No native runtime.
Executed Python:
```python
import numpy as np
rng=np.random.default_rng(9606); n=20000
s=rng.choice([-1,1],n); Q=100.; p0=100.; f=rng.uniform(0,1,n); q=Q*f
D=rng.normal(.015,.05,n); S=rng.uniform(.005,.025,n); I=.04*f; H=rng.normal(.12,.15,n)
pfill=p0+s*(D+S+I); end=p0+s*H
for rate in [0,.0002,.0005,.001]:
 fee=q*pfill*rate; funding=q*p0*.0001*s
 delay=q*D; spread=q*S; impact=q*I; opp=(Q-q)*H
 direct=s*(q*(pfill-p0)+(Q-q)*(end-p0))+fee
 assert np.allclose(direct,delay+spread+impact+opp+fee)
 gross=Q*H; net=gross-direct-funding
 assert np.allclose(net,s*q*(end-pfill)-fee-funding)
 wrong=net-spread-impact-fee
 print(rate,*[round(float(x.mean()),5) for x in [gross,delay,spread,impact,opp,fee,funding,net,wrong]])
```
stdout:
0 12.0295 0.75387 0.74252 1.32194 6.06918 0.0 -7e-05 3.14207 1.07761
0.0002 12.0295 0.75387 0.74252 1.32194 6.06918 0.99388 -7e-05 2.14819 -0.91015
0.0005 12.0295 0.75387 0.74252 1.32194 6.06918 2.4847 -7e-05 0.65736 -3.8918
0.001 12.0295 0.75387 0.74252 1.32194 6.06918 4.96941 -7e-05 -1.82734 -8.86121
20k common synthetic paths x4 fee arms, 160k elementwise identity comparisons. One entry, terminal mark not exit fill; no exit fees, synthetic signed funding at reference price, no historical fee tiers, maker rebates or separate adverse selection experiment. H is planted signed terminal move. No actual market calibration. Opportunity cost signed, analytical not cash. Markout diagnostic not additive if already in terminal PnL. Static spread and incremental impact separated by construction only. Native fee once per fill, funding once per settlement, use actual fill prices for ledger; TCA separate analytical view with decision/arrival/quote/fill/terminal references and missing-data flags. No second deduction of implicit costs or opportunity cost. No PRD changes, no Dot interruption, no new gate, no real trading.