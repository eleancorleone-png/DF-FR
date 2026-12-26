# PL02 — Unified linear-perpetual margin model, 2026-12-26
Independent research; no PRD changes, Dot interruption, live orders or new gates. PL01 fixed archive af5c366c25727571b3d7fb44fd7697dc60956613 read. Native runtime remains unverified.
## External evidence
Binance https://www.binance.com/en/support/faq/detail/360033162192 (cross leverage changes allowed; open isolated position cannot reduce configured leverage; maintenance independent of selected leverage; hedge gross notional shared tier).
https://www.binance.com/en/support/faq/detail/b3c689c1f50a44cabb3a84e663b81d93 (maintenance N*r-d; tier at liquidation price must be consistent; other cross PnL and maintenance).
https://www.binance.com/en/support/faq/detail/360033525271 (mark trigger, cancel orders and attempt reduction; trigger not execution).
Hyperliquid https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margin-tiers (r=1/(2*max leverage), deduction recurrence); https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margining (cross/isolated, leverage checked on opening, existing leverage increase supported, isolated margin transfers separately constrained); https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (mark trigger, book liquidation, backstop below 2/3 MM, partial rules). Current documented rules not historical proof.
Freqtrade source freqtrade/exchange/binance.py blob f166b393e492baf460d9a83c67d8821671411f3e read: dry_run_liquidation_price uses maintenance ratio/amount at entry notional, cross terms; use as comparator only, not tier-crossing oracle.
## Derivation
Linear one-way single collateral, signed q, entry e, mark p, wallet W excluding unrealized PnL. N=abs(q)*p, IM=N/L (simplified), MM=N*r_k-d_k; d_k=d_(k-1)+b_k*(r_k-r_(k-1)). Cross gap W+sum(q_i*(p_i-e_i))-sum(MM_i); isolated gap uses allocated wallet and its own position only. For target position let A=other PnL-other MM (zero isolated); root p=(q*e-W-A-d_k)/(q-abs(q)*r_k). Enumerate tiers, retain nonnegative root consistent with notional at root. No root is not automatically safe; evaluate current gap. Fees, funding booked in wallet, open-order reserves separate; multi-asset collateral, hedge mode, liquidation execution not covered.
## Actual synthetic run
Python Fraction exact arithmetic, synthetic tiers (lower,rate,deduction,max leverage)=(0,1%,0,10),(1000,2%,10,5),(3000,4%,70,3). Not real venue schedule.
Executed code:
```python
from fractions import Fraction as F
from itertools import product
T=[(F(0),F(1,100),F(0),10),(F(1000),F(2,100),F(10),5),(F(3000),F(4,100),F(70),3)]
def tier(n):return max((t for t in T if t[0]<=n),key=lambda t:t[0])
def mm(n):
 b,r,d,l=tier(n);return n*r-d
def integral(n):return sum(max(F(0),min(n,T[i+1][0] if i+1<len(T) else n)-b)*r for i,(b,r,d,l) in enumerate(T))
def gap(p,q,e,w,other):return w+other+q*(p-e)-mm(abs(q)*p)
def root(q,e,w,other):
 for i,(b,r,d,l) in enumerate(T):
  p=(q*e-w-other-d)/(q-abs(q)*r)
  if p>=0 and tier(abs(q)*p)==T[i]:return p
 return None
n=0
for x in range(0,5001):assert mm(F(x))==integral(F(x));n+=1
roots=0;missing=0
for q,e,w,o in product([-20,-10,-2,2,10,20],[50,100,200],[50,200,500,1000],[-50,0,100]):
 q,e,w,o=map(F,(q,e,w,o));p=root(q,e,w,o)
 if p is None:missing+=1;continue
 assert gap(p,q,e,w,o)==0
 eps=min(F(1,100),p/2)
 if eps:assert gap(p+eps,q,e,w,o)*q>0 and gap(p-eps,q,e,w,o)*q<0
 roots+=1
accepted=rejected=0
for n,e,old,new,mode in product([500,1000,2000,4000],[100,500,1000],[1,2,5,10],[1,2,5,10],['cross','isolated']):
 ok=new<=tier(F(n))[3] and F(n,new)<=e and not(mode=='isolated' and new<old)
 state=(n,e,old);after=(n,e,new) if ok else state
 assert after[:2]==state[:2] and (ok or after==state)
 accepted+=ok;rejected+=not ok
print(dict(tier_checks=5001,root_cases=roots,nonnegative_root_absent=missing,admission_accept=accepted,admission_reject=rejected))
```
Actual output: tier_checks=5001, root_cases=187, nonnegative_root_absent=29, admission_accept=118, admission_reject=266. Admission is synthetic conservative policy with Binance isolated restriction, not venue equivalence; some old configurations may be inadmissible; no engine or event-path validation. Root absent classification not independently verified. Assertions check algebra and constructed state invariance, not implementation of transactional rollback.
## Minimal adapter
Shared pure tier/MM/gap/root functions; venue-specific admission, collateral allocation and liquidation policy. Separate configured leverage, target quantity, collateral transfer events; no PnL from leverage setter. Explicit effective-time rule snapshot; unknown history remains unknown. Use Nautilus native account/position/order where verified; DF-FR existing ledger independent comparator. Mark trigger vs execution distinct, no fabricated intrabar path or fills. Hyperliquid opening check not blanket ongoing IM enforcement; Binance isolated restriction not universal. Native runtime and actual historical tiers HOLD.