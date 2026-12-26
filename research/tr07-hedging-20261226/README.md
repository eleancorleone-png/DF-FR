# TR07 hedge research
Read TR01–06 and PL01–05 README files and native book README on default branch, not fixed refs this round. R/FSR/ER not reread. External sources https://nautilustrader.io/docs/latest/concepts/positions/ and https://nautilustrader.io/docs/latest/integrations/binance/ (latest, not pinned). Fixed rc11 enums.rs blob 12f26b6d6b14b2e4042d056c158b7279242e4b94 and exchange.rs ae38046dd707c72c596bc3c4cc3b9074629ff623 confirm Netting/Hedging and venue OMS propagation, not runtime parity. Academic literature search did not yield usable results.
Minimum variance h=cov(x,y)/var(y); net notional 1-h, gross 1+abs(h). Cointegration is a stationary linear combination of nonstationary levels, not correlation. Spot-perp basis and funding remain distinct.
Actual Python:
```python
import numpy as np
rng=np.random.default_rng(9707); n=4096; T=120
x=rng.normal(0,.02,(n,T)); z=rng.normal(0,.02,(n,T)); rho=np.r_[np.full(60,.9),np.full(60,.1)]
y=.8*(rho*x+np.sqrt(1-rho**2)*z)
for name,h in [('unhedged',np.zeros_like(x)),('equal',np.ones_like(x)),('fixed',np.full_like(x,.9/.8)),('rolling',np.column_stack([np.full((n,20),.9/.8),np.stack([np.clip((x[:,t-20:t]*y[:,t-20:t]).sum(1)/np.maximum((y[:,t-20:t]**2).sum(1),1e-12),0,2) for t in range(20,T)],1)]))]:
 gross=x-h*y; fees=.0005*(np.abs(np.diff(np.column_stack([np.zeros(n),h,np.zeros(n)]),axis=1)).sum(1)+2); funding=.0001*h.sum(1); net=gross.sum(1)-fees+funding
 print(name,*(round(float(v),6) for v in [gross[:,:60].std(),gross[:,60:].std(),net.mean(),net.std(),fees.mean(),funding.mean(),((1+h)/5).mean()]))
for delay in [0,1,3,10]:
 residual=x[:,:delay].sum(1); print('delay',delay,round(float(np.quantile(abs(residual),.95)),6))
```
stdout:
```
unhedged 0.020031 0.020003 -0.012458 0.223949 0.001 0.0 0.2
equal 0.008941 0.024329 0.001052 0.203473 0.002 0.012 0.4
fixed 0.008712 0.025529 0.002741 0.211058 0.002125 0.0135 0.425
rolling 0.008872 0.020983 -0.001919 0.178475 0.003807 0.008825 0.347089
delay 0 0.0
delay 1 0.040343
delay 3 0.068455
delay 10 0.12266
```
Columns regime step volatility, regime step volatility, cumulative additive net mean/std, fee proxy, funding credit proxy, gross/5 IM proxy. 4096 shared paths x120 x4. No price quantity rebalancing fees beyond weight changes, no compounding, margin admission or liquidation, no actual spot/perp basis or cointegration test. Fixed ratio uses known initial population parameters; rolling uncentered regression prior 20 steps, initial oracle ratio. Funding positive by construction. Delay measures first leg standalone exposure, not full asynchronous lifecycle. No empirical profit claim. Reuse native OMS and fills, distinguish virtual strategy positions from venue net exposure, aggregate actual margin by venue rules, group legs by intent ID, reconcile partial fills and residual exposure; no assumed atomic execution. Existing ledger and PL risk core, TR06 cost attribution. No PRD change, Dot interruption, new gate or real trading.