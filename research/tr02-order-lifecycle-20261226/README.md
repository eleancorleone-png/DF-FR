# TR02 scoped order lifecycle — 2026-12-26
Read TR01 87fbbe1f09b9073158f0399fc70afff05def3dcd, R25 f566e1800f53f9727aeb47937caa8c629b5132da (64 native IOC cases plus 32 prior), PL05 cd7d6333904aee057f3ab31a67c55d7fe3d0771b. No rerun of native evidence.
External actual search https://nautilustrader.io/docs/latest/concepts/orders/ and https://nautilustrader.io/docs/latest/concepts/execution/algorithms/ : market, limit, stop market/limit, IOC/FOK, post/reduce only, native TWAP in latest docs. Latest not pinned; VWAP is volume weighted benchmark, not confirmed native algorithm. Fixed v2.0.0rc11 source actually read: crates/model/src/orders/limit.rs f4e17bffb312917c8619346954c7f7eb65415292, stop_limit.rs b7c697a5f5e8e889716bcf612bda6bac922bec21, crates/model/src/enums.rs 12f26b6d6b14b2e4042d056c158b7279242e4b94. Fields post/reduce only, trigger price, IOC/FOK and OCO/OTO partial/full enums verified; not runtime semantics.
## Executed Python
```python
from itertools import product
from fractions import Fraction as F
from collections import Counter
c=Counter()
for side,q,depth,kind,limit in product([-1,1],[1,3,5],[0,2,4],['market','IOC','FOK','post'],[99,101]):
 p=100+side; marketable=side*(limit-p)>=0
 eligible=kind=='market' or marketable
 fill=min(q,depth) if eligible else 0
 if kind=='FOK' and fill<q: fill=0
 if kind=='post': fill=0
 status='rejected' if kind=='post' and marketable else 'resting' if kind=='post' else 'filled' if fill==q else 'canceled'
 assert 0<=fill<=q and fill<=depth
 assert kind!='FOK' or fill in (0,q)
 assert kind!='post' or fill==0
 c[kind,status]+=1
print(sorted(c.items()))
for side,gap,depth in product([-1,1],[0,5,20],[0,2,10]):
 trigger=100-side*5; p=trigger-side*gap; limit=trigger-side*2
 market=min(10,depth); stoplimit=market if side*(p-limit)>=0 else 0
 assert stoplimit<=market
print('gap cases',18)
for first,late,exitqty in product([1,3,5],[0,1,4],[0,1,3]):
 closed=min(first,exitqty); position=first-closed+late
 naive=max(0,first-closed) if closed==0 else 0
 assert position>=0
 c['unprotected']+=position>naive
print('bracket cases',27,'unprotected',c['unprotected'])
for order in [('fill','cancel'),('cancel','fill')]:
 filled=0; canceled=False
 for e in order:
  if e=='cancel': canceled=True
  elif not canceled: filled+=2
 print(order,filled,5-filled)
prices=[100,105,95,110]; volumes=[1,2,5,2]; q=F(10)
for name,weights in [('immediate',[1,0,0,0]),('TWAP',[F(1,4)]*4),('oracle_VWAP',[F(v,sum(volumes)) for v in volumes])]:
 assert sum(weights)==1
 print(name,float(sum(p*w for p,w in zip(prices,weights))))
```
Actual stdout:
```
[(('FOK', 'canceled'), 30), (('FOK', 'filled'), 6), (('IOC', 'canceled'), 30), (('IOC', 'filled'), 6), (('market', 'canceled'), 24), (('market', 'filled'), 12), (('post', 'rejected'), 18), (('post', 'resting'), 18)]
gap cases 18
bracket cases 27 unprotected 21
('fill', 'cancel') 2 3
('cancel', 'fill') 0 5
immediate 100.0
TWAP 102.5
oracle_VWAP 100.5
```
144 single-level cases, duplicated market limit input intentionally irrelevant; canceled may include partial fill. 18 gap cases use side as position direction, exit opposite. 27 constructed bracket cases compare deliberately naive protection cancellation (including partial exits) and late parent fill; not measured bug frequency. Two authoritative event sequences, not network arrival reconciliation. VWAP uses future realized volume, oracle benchmark only; full fill, no impact, no fees. No native runtime, no reduce-only runtime test, no passive queue simulation. 
## Minimal integration
Reuse R25 IOC and existing ledger, native order factory and events, verify fixed runtime before enabling additional types. Separate order intent, venue accepted/triggered, cumulative fill, canceled remainder, position and protection. Cancel request not cancel confirmation; deduplicate by execution identity, reconcile late reports by authoritative event history. OTO/OCO/OUO venue semantics differ; protection reconciled to actual residual position on each fill, reduce-only and no overclose; do not assume OCO atomic. TWAP native candidate pending pinned verification, VWAP benchmark then causal forecast-volume schedule only if needed. No duplicate engine, no PRD change, no Dot interruption, no new gate, no real trading.
