# TR09 scoped rule sensitivity
2026-12-26. Read TR01–08, PL02/05 and native book README via default branch, blobs respectively 6896693986c02ab99882f210bfa8c71d6e520815,512028ac89318fd6f1c27b662f90a47a4348af98,53309d12f1bf0072cb380832d26fb61c2273d688,1d65ed0ef502475a8a2f1d04db36827387416bd0,80830b9f685a15923fd661ad4dc24a74e03a4ee0,342b9bbac8c9699a8003961a6dd8ebce23202519,4ce20b8bcdc019f6b9178d935c2848e5f94491c8,d45e887d1eb9641967dca771f93faad11fc9a0ca,645246315cdeb9dbcef4094635484adbc8bba750,b44ae2024f4f41e870a8075ff3b37bd250f44e18,6eed9bf4d26f3704faba194173f404d0ba7c26fa. R/FSR not reread.
Official sources actually searched: https://developers.binance.com/zh-CN/docs/products/derivatives-trading-usds-futures/common-definition (price/lot/market lot/min notional/mark price bands); https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/tick-and-lot-size (five significant figures except integer, decimal cap); https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding (hourly oracle-based settlement); /trading/fees (rolling 14-day tiers); /trading/margin-tiers and /trading/contract-specifications (tier and order limits). Current docs not historical snapshots. Fixed Nautilus rc11 crates/model/src/instruments/crypto_perpetual.rs blob e1ed4266130619c5d4f85fc84cd36ad09c3f03ab confirms increments, min notional, max quantity, initial margin fields. No runtime.
Actual Python:
```python
import numpy as np
rng=np.random.default_rng(9909); n=20000
p=rng.integers(10000,100000,n)/100; E=rng.uniform(10,500,n); N=E*rng.uniform(.1,6,n); s=rng.choice([-1,1],n); delta=rng.normal(0,.04,n); ret=rng.normal(.002,.025,n); raw=p*(1+s*delta)
for name,step,mn,band,L,fee in [('A',.01,5,.05,5,.0005),('B',.001,10,.03,3,.00035),('A_changed',.02,20,.025,3,.0007)]:
 q=np.floor(N/p/step)*step; tick=.01 if name!='B' else np.maximum(.001,10.**(np.floor(np.log10(np.maximum(raw,.001)))-4)); px=np.where(s==1,np.floor(raw/tick),np.ceil(raw/tick))*tick
 valid=(q*px>=mn)&(q>0)&(s*(px-p)<=band*p)&(q*px/L+q*px*fee<=E)
 pnl=np.where(valid,q*px*(ret-2*fee-.0001*s),0)
 print(name, int(valid.sum()),round(np.mean(N-q*p),4),round(np.mean(np.where(valid,q*px/L/E,0)),6),round(pnl.mean(),6))
 assert np.all(q*p<=N+1e-8)
```
stdout:
A 14778 2.7414 0.376611 0.740487
B 7413 0.2755 0.192371 0.200085
A_changed 6848 5.505 0.179598 0.10179
Columns accepted count, mean quantity-rounding notional loss at reference price, mean IM/equity including rejected as zero, mean hypothetical net PnL per intent. 60000 intent evaluations. All parameters synthetic, not Binance or HL exact rules. B significant-digit proxy lacks integer exception and full decimal cap. Float arithmetic not production validation. Quantity cap at reference price not limit price. Accepted assumed filled; planted signed return, fee proxy both legs at same notional, one funding proxy; no tier transition, historical rules, position caps, or actual sequential rule change. Joint parameters cannot isolate causal effects. Use Decimal exact validation, side-aware limit rounding, effective-time rule snapshots, separate raw intent/normalized order/venue response; native instruments for static fields, thin venue adapter for dynamic price rules, tiers, fee and funding timing, preserve unknown historical rules, no forced rounding up or fabricated fills. No PRD change, Dot interruption, new gate, real orders.