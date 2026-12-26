# PL03 factorial synthetic simulation — 2026-12-26
PL01 af5c366c25727571b3d7fb44fd7697dc60956613; PL02 f7074fffe6d39ead6d33d03b56a9837f302c5ca2 actual commit diff read. No PRD change, no live trading, no Dot interruption.
External: https://doi.org/10.3905/jpm.2010.36.4.060 ; https://portfoliooptimization.org/riskfoliolib/portfolio.html ; https://github.com/dcajasn/Riskfolio-Lib/blob/master/riskfolio/src/Portfolio.py . ERC risk contribution w_i(Sigma w)_i / sqrt(w'Sigma w); fractional Kelly approximation lambda Sigma^-1 mu under small returns and unconstrained assumptions. Riskfolio supports risk contribution constraints and exact/approx log growth; not installed or benchmarked.
Executed Python NumPy seed 3103, 256 paths x 240 steps x 8 arms. Reproduction:
```python
import numpy as np,itertools,json
rng=np.random.default_rng(3103); P,T=256,240
sig=rng.choice([-1,1],(P,T)); noise=rng.normal(size=(P,T)); vol=np.tile(np.repeat([.012,.045,.018,.07],60),(P,1)); jumps=rng.choice([0.,-.25,.25],(P,T),p=[.994,.003,.003]); funding=rng.normal(.0001,.0002,(P,T)); results=[]
for edge,size,lev in itertools.product([0,.002],['fixed','dynamic'],['fixed','dynamic']):
 r=np.clip(edge*sig+vol*noise+jumps,-.8,.8); E=np.full(P,1000.); peak=E.copy(); dd=np.zeros(P); q=np.zeros(P); price=np.ones(P)*100; fees=np.zeros(P); fund=np.zeros(P); liquid=np.zeros(P,bool); rejects=0
 for t in range(T):
  v=np.std(r[:,max(0,t-20):t],axis=1) if t>=5 else np.full(P,.025)
  L=np.full(P,5.) if lev=='fixed' else np.where(v>.035,2.,5.)
  margin=np.full(P,200.) if size=='fixed' else np.maximum(E,0)*np.clip(.2*.025/np.maximum(v,.005),.05,.4)
  target=sig[:,t]*margin*L/price; target=np.where(liquid,0,target); fee=np.abs(target-q)*price*.0005
  ok=(np.abs(target)*price/L+fee<=E)&~liquid; rejects+=int(np.sum(~ok&~liquid)); target=np.where(ok,target,q); fee=np.abs(target-q)*price*.0005; E-=fee;fees+=fee;q=target
  new=price*(1+r[:,t]); E+=q*(new-price); f=q*new*funding[:,t]; E-=f;fund+=f;price=new
  hit=(E<=np.abs(q)*price*.01)&(q!=0)&~liquid; close=np.where(hit,np.abs(q)*price*.0005,0); E-=close;fees+=close;q=np.where(hit,0,q);liquid|=hit
  peak=np.maximum(peak,E);dd=np.maximum(dd,(peak-E)/peak)
 close=np.abs(q)*price*.0005;E-=close;fees+=close;dd=np.maximum(dd,(peak-E)/peak)
 results.append(dict(edge=edge,size=size,leverage=lev,mean_return=round(float(np.mean(E/1000-1)),6),median_return=round(float(np.median(E/1000-1)),6),mean_dd=round(float(dd.mean()),6),fee=round(float(fees.mean()),3),funding=round(float(fund.mean()),3),liquidations=int(liquid.sum()),rejects=rejects))
print(json.dumps(results))
```
Actual output columns edge,size,lev,mean return,median return,mean DD,mean fees USD,mean signed funding paid USD,liquidation count,rejected steps:
0,F,F,-.110677,-.098035,.658147,115.107,-.096,56,877
0,F,D,-.073664,-.069689,.443698,85.647,.142,5,170
0,D,F,-.119040,-.238071,.511676,116.636,.247,0,0
0,D,D,-.108197,-.205548,.456133,102.206,.308,0,0
.002,F,F,.381318,.392967,.484386,120.398,.036,12,200
.002,F,D,.264187,.279107,.309080,85.886,.195,1,69
.002,D,F,.423975,.265202,.420167,148.114,.352,0,0
.002,D,D,.352007,.234722,.367603,125.602,.444,0,0
Limitations: synthetic paths not market evidence; edge changes generated returns (common random shocks, not identical prices across edge arms); within each edge arm identical paths. Fixed means fixed margin allocation, not fixed quantity. Leverage coupled to target exposure; no isolated collateral, tier schedule, order book, intrabar path, exchange liquidation execution, or native engine. Rejected target retains old position; no independent configured leverage state, no separate leverage-only transition. No risk parity/Kelly batch experiment. No statistical inference or strategy admission. Negative equity may remain after gap; drawdown may exceed 100%. No native integration claim.
Minimal interface separate signal, target gross exposure, allocation policy, configured leverage, margin mode, venue rule snapshot, execution policy. Keep leverage-only event distinct from order; compare equal-exposure arms and add multiasset risk budget and fractional Kelly with out-of-sample estimation later. Reuse existing DF-FR ledger and native engine, Riskfolio optional for research optimization only.
