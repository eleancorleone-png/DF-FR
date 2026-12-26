# PL05 margin pool comparison — 2026-12-26
Independent synthetic research; no PRD change, no Dot interruption, no real orders. Read fixed PL01 af5c366c25727571b3d7fb44fd7697dc60956613, PL02 f7074fffe6d39ead6d33d03b56a9837f302c5ca2, PL03 d53e139428092846c38ba6dcc63d78ad914752f8, PL04 b29d4e00754df566f5721889d2993a4aad8f6cfe.
Sources actually opened/searched: https://www.binance.com/en/support/faq/detail/b3c689c1f50a44cabb3a84e663b81d93 ; https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margining ; https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations ; https://github.com/freqtrade/freqtrade/blob/develop/docs/leverage.md ; https://github.com/freqtrade/freqtrade/issues/12351 . Binance cross uses other positions' PnL/MM, isolated excludes them. HL mark trigger, book liquidation then backstop; cross configured leverage alone does not change liquidation price at fixed exposure/collateral. Freqtrade warns cross influence may not be fully simulated; not a replacement engine. Moving develop docs not pinned.
## Executed Python
```python
import numpy as np
rng=np.random.default_rng(5105)
P,T=512,120
z=rng.normal(size=(P,T,3)); common=rng.normal(size=(P,T,1)); sig=rng.choice([-1,1],(P,T,3)); vol=np.repeat([.02,.07,.03],40)[None,:,None]
r=np.clip(vol*(.7*common+np.sqrt(.51)*z)+rng.choice([0.,-.35,.35],(P,T,3),p=[.99,.005,.005]),-.8,.8)
fund=rng.normal(.0001,.0002,(P,T,3))
for mode,groups in [('cross',[[0,1,2]]),('isolated',[[0],[1],[2]]),('mixed',[[0,1],[2]])]:
 for dynamic in [False,True]:
  E=np.tile(np.array([len(g)*1000/3 for g in groups]),(P,1)); q=np.zeros((P,3)); price=np.ones((P,3))*100; dead=np.zeros_like(E,dtype=bool); peak=np.full(P,1000.); dd=np.zeros(P); fees=np.zeros(P); funding=np.zeros(P); triggers=spill=reject=0; utilization=0
  for t in range(T):
   L=np.where(np.std(r[:,max(0,t-10):t],axis=1)>.045,2.,5.) if dynamic and t>=5 else np.full((P,3),5.)
   target=sig[:,t]*600/price
   for j,g in enumerate(groups):
    old=q[:,g]; new=target[:,g]; fee=np.sum(abs(new-old)*price[:,g],axis=1)*.0005; im=np.sum(abs(new)*price[:,g]/L[:,g],axis=1); ok=(im+fee<=E[:,j])&~dead[:,j]; reject+=np.sum(~ok&~dead[:,j]); new=np.where(ok[:,None],new,old); fee=np.sum(abs(new-old)*price[:,g],axis=1)*.0005; E[:,j]-=fee; fees+=fee; q[:,g]=new; utilization+=np.sum(np.divide(np.sum(abs(new)*price[:,g]/L[:,g],axis=1),np.maximum(E[:,j],1e-9),out=np.zeros(P),where=E[:,j]>0)*len(g)/3)
   nxt=price*(1+r[:,t]); pnl=q*(nxt-price); f=q*nxt*fund[:,t]; funding+=f.sum(1)
   for j,g in enumerate(groups):
    E[:,j]+=(pnl[:,g]-f[:,g]).sum(1); mm=(abs(q[:,g])*nxt[:,g]*.01).sum(1); hit=(E[:,j]<=mm)&~dead[:,j]&(mm>0); triggers+=hit.sum(); spill+=np.sum(hit[:,None]&(pnl[:,g]>0)); fee=np.where(hit,(abs(q[:,g])*nxt[:,g]).sum(1)*.0005,0); E[:,j]-=fee; fees+=fee; q[:,g]=np.where(hit[:,None],0,q[:,g]); dead[:,j]|=hit
   price=nxt; total=E.sum(1); peak=np.maximum(peak,total); dd=np.maximum(dd,1-total/peak)
  close=(abs(q)*price).sum(1)*.0005; fees+=close; total=E.sum(1)-close; dd=np.maximum(dd,1-total/peak)
  print(mode,dynamic, 'return',round(np.mean(total/1000-1),6),'dd',round(dd.mean(),6),'fee',round(fees.mean(),3),'fund',round(funding.mean(),3),'triggers',triggers,'affected_accounts',dead.any(1).sum(),'positive_pnl_closed',spill,'reject',reject,'util',round(utilization/(P*T),6))
```
Actual stdout:
```
cross False return -0.104828 dd 0.581223 fee 100.409 fund 0.011 triggers 71 affected_accounts 71 positive_pnl_closed 40 reject 2806 util 0.439852
cross True return -0.064758 dd 0.564336 fee 89.88 fund -0.051 triggers 66 affected_accounts 66 positive_pnl_closed 36 reject 8520 util 0.655881
isolated False return -0.093102 dd 0.549312 fee 87.108 fund 0.084 triggers 537 affected_accounts 371 positive_pnl_closed 0 reject 8906 util 0.377531
isolated True return -0.102332 dd 0.549458 fee 77.523 fund -0.016 triggers 552 affected_accounts 376 positive_pnl_closed 0 reject 24439 util 0.593804
mixed False return -0.084783 dd 0.557516 fee 93.461 fund 0.049 triggers 283 affected_accounts 245 positive_pnl_closed 24 reject 5968 util 0.412501
mixed True return -0.072518 dd 0.550263 fee 83.248 fund -0.215 triggers 289 affected_accounts 256 positive_pnl_closed 25 reject 16472 util 0.623853
```
512 paths x120 steps x6 arms x3 assets. No injected edge. Same desired exposure, actual paths diverge on rejection and liquidation. Pool equity allocated proportional to asset count, no free wallet or transfers. Dynamic leverage is candidate admission input, not persisted configuration event; rejected targets retain positions; IM utilization uses candidate L even on rejection and is not actual reserved margin, may exceed 1. Reject counts pool decisions, not comparable denominators. Whole-pool forced close at sampled mark, no real fills, negative equity retained in pool, no deficit settlement, no tier schedule, no exchange equivalence. Positive pnl closed means current price step only, not lifetime profit. Trigger count pool-level, affected accounts any pool, not whole account insolvency. No inference or strategy qualification.
## Minimal integration
Pool ID per position, partition collateral without double counting, per-pool equity and MM using PL02, shared execution and funding ledger, distinct configure leverage/transfer/target/fill/mark/trigger events. Venue-specific restrictions and partial/backstop liquidation separate. Cross and isolated basic simulation recommended; mixed only where venue supports; dynamic mode changes and portfolio margin deferred. Native runtime verification remains open; no measured engineering savings. Preserve existing exact ledger as independent comparator. No new gate or PRD edit.
