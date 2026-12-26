# ER08 — Wealth-weighted market coevolution
2026-12-26. Virtual only, no PRD changes.
Actual targeted excerpts read ER01–07, FSR06–07, R11 (10 files). FSR07 already models adoption and price feedback; new distinction is capital share versus headcount, with realized payoff updating capital weights. Prior experiments not rerun.
External actual retrieval: Santa Fe ASM https://sites.santafe.edu/~wbarthur/Papers/Arthur-HollandStockMarket.pdf ; Tesfatsion ACE https://faculty.sites.iastate.edu/tesfatsi/archive/tesfatsi/afinance.htm ; Lo https://doi.org/10.1093/oso/9780199681143.001.0001 ; Brock Hommes https://doi.org/10.1016/S0165-1889(98)00011-6 ; wealth selection https://doi.org/10.1016/j.jebo.2009.11.006 ; Blume Easley https://easley.economics.cornell.edu/docs/annrev-final.pdf ; crisis ABM https://doi.org/10.1146/annurev-financial-110716-032556 ; reflexive toy https://doi.org/10.1016/j.physa.2009.09.037 . Soros original inherited FSR07, not newly read. Abstracts/excerpts.
Derivation: positive wealth W_i, gross growth G_i>0, shares w_i'=w_i G_i/sum(wG). For two types log odds change log G_T-log G_F. For fixed action a_i, change in wealth-weighted mean action = Cov_w(a,G)/E_w G. Equal headcount does not imply equal influence: 20 agents each type, 90% capital in trend type yields weighted action .8 if actions +1/-1, headcount mean zero. Counterexample: equal G leaves shares unchanged regardless of price volatility. With x_next=.85x+.1g sum(w a)+e, fundamental a=-tanh(5x), trend a=tanh(5(x-prev)), local fixed-share linear recurrence x_next=(.85-.5g(1-wT)+.5g wT)x-.5g wT prev+e. Stability depends on both coefficients, not merely agent count or g. Not a market clearing or self-financing model; exponential payoff is a synthetic fitness/wealth proxy, not executable trading return.
Actual NumPy experiment, initial broadcasting error corrected before successful run:
```python
import numpy as np
r=np.random.default_rng(20261226); shocks=r.normal(0,.012,(200,500)); out=[]
for g in [0,.6,1.4]:
 for evolve in [False,True]:
  w=np.ones((200,40))/40;x=np.zeros(200);prev=x.copy();hist=[]
  for e in shocks.T:
   a=np.concatenate([np.repeat((-np.tanh(5*x))[:,None],20,1),np.repeat(np.tanh(5*(x-prev))[:,None],20,1)],1)
   y=.85*x+g*(w*a).sum(1)*.1+e
   ret=y-x
   if evolve:
    w*=np.exp(a*ret[:,None]);w/=w.sum(1,keepdims=True)
   prev,x=x,y;hist.append(x.copy())
  h=np.array(hist)
  out.append((g,evolve,float(np.sqrt(np.mean(h*h))),float(np.mean(abs(h)>.1)),float(w[:,20:].sum(1).mean()),float(np.mean((w*w).sum(1)))))
print(out)
```
Actual output g,evolve,RMS,tail fraction,trend share,HHI:
0 F .022663350772166198 0 .5 .025
0 T .022663350772166198 0 .4456128734882347 .025299278393327393
.6 F .017987102458719834 0 .5 .025
.6 T .01772552491582013 0 .4469152786183957 .025285122157032748
1.4 F .01647247067645544 0 .5 .025
1.4 T .016066540161183952 0 .44754000050680104 .025278518570807033
200 paired paths x500 x6 arms, 40 agents, 24 million agent-periods; within type identical agents so effectively two types. No crisis at abs(x)>.1, stronger coupling stabilizes in this parameter range; negative result, not general proof. No actual wealth ledger, no causal real market claim, no independent replication.
Dot optional reuse R11/FSR07: paired exogenous replay vs interactive scenario, fixed vs evolving capital shares, distinguish wealth from strategy count, report concentration and price deviations; keep ER01–06 execution/cost/risk limits. Future economics reuse as abstract resource-weighted interaction, not macro model. No new gates.
