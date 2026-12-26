# PL04 minimal integration — 2026-12-26
Scoped independent research, not PRD or gate. Read PL01 af5c366c25727571b3d7fb44fd7697dc60956613, PL02 f7074fffe6d39ead6d33d03b56a9837f302c5ca2, PL03 d53e139428092846c38ba6dcc63d78ad914752f8 and latest Dot index 015a2036b1944e8ca34286822763948bb5c60c85 (32 stress scenarios, 327936 checks, 644 static queries, no fill truth). No newer Dot commit observed in latest six.
## Compatibility
Fixed upstream https://github.com/nautechsystems/nautilus_trader/blob/v2.0.0rc11/python/pyproject.toml: Python >=3.13,<3.16, LGPL-3.0-only, no mandatory Python dependencies, maturin 1.16.0. Existing native runtime preferred; no upgrade. https://pypi.org/project/riskfolio-lib/ metadata requires numpy>=1.26.4 scipy>=1.16.1 Python>=3.11, numerous other dependencies; optional separate research environment, version and license compatibility not resolved. No native integration tested.
## Executed reproducible Python
Python 3.13.5 NumPy 2.3.5 SciPy 1.17.0.
```python
import numpy as np
from scipy.optimize import minimize
from fractions import Fraction as F
s=np.array([.01,.02,.04]); C=np.diag(s)@np.array([[1,.3,.2],[.3,1,.4],[.2,.4,1]])@np.diag(s)
f=lambda x:.5*x@C@x-np.log(x).sum()/3
r=minimize(f,1/s,jac=lambda x:C@x-1/(3*x),bounds=[(1e-8,None)]*3,method='L-BFGS-B',options={'gtol':1e-12,'ftol':1e-15})
w=r.x/r.x.sum(); print(r.success,w,w*(C@w)/(w@C@w))
mu=np.array([.0003,.0004,.0005]); k=.25*np.linalg.solve(C,mu)
rng=np.random.default_rng(4104); R=rng.multivariate_normal(mu,C,(512,120))
for name,a in [('equal',np.ones(3)/3),('erc',w),('kelly',k),('kelly_equalgross',k/abs(k).sum())]:
 E=np.column_stack([np.ones(512),np.cumprod(1+R@a,axis=1)])
 print(name,abs(a).sum(),np.mean(E[:,-1]-1),np.mean(np.max(1-E/np.maximum.accumulate(E,axis=1),axis=1)))
n=0
for q in [-4,-1,1,4]:
 for p in [80,100,120]:
  for l in [1,2,5,10]:
   for m in [1,2,5,10]:
    N=abs(q)*p; E=1000+q*(p-100)
    assert F(N,l)*l==F(N,m)*m==N; assert F(N,m)<=E; n+=1
print(n)
```
Actual output: ERC weights .58878874,.26981094,.14140032; risk shares each .33333333; quarter Kelly .65303430,.13769789,.01793371. 512 common paths x120 x4=245760 steps. gross/mean return/mean max DD: equal 1/.0435625332/.1954482516; ERC 1/.0433584873/.1333771543; Kelly .8086658971/.0344930173/.0867667126; normalized Kelly 1/.0429200040/.1062857872. 192 equal-exposure algebra/admission checks passed, all deliberately feasible; no native leverage events or rejection tests here. Portfolio simulation frictionless constant weights, known synthetic distribution parameters, no fees/funding/margin, not market evidence; normalized Kelly not quarter Kelly. No prediction discovery.
## Dot handoff (optional, no interruption)
1. Keep existing native version, static book and exact ledger. Explicit default leverage. Verify native margin account/order/fill lifecycle on installed host using small long/short synthetic sequence; avoid duplicate engine.
2. Shared PL02 tier/MM/gap functions; venue-specific effective-time rules and admission. Distinct events TargetExposure, ConfigureLeverage, CollateralTransfer, Fill, Funding, Mark; configuration change must not invent fill/PnL. Atomic validation and reservation recalculation; rejection leaves state unchanged. Native setter alone insufficient; Python set_margin_model mutation not assumed. If native hooks inadequate, retain independent risk overlay and label proxy rather than claim venue equivalence.
3. Minimal inputs signed target notional per instrument, configured leverage, margin mode, rule snapshot ID, execution policy. Outputs quantity, reserved IM, MM, free collateral, equity, fee/funding, trigger status, evidence scope. Preserve actual fills vs proxy distinction. One canonical account state, existing ledger independent comparator.
4. Optional research allocator NumPy/SciPy already sufficient for ERC and approximate fractional Kelly; Riskfolio only when constraints justify dependency. Compare equal gross and risk matched arms; estimates trained on prior data only. Do not add this as Stage A gate.
5. Reuse native accounting, position and execution only after parity tests; existing 327936 checks are scoped, not proof of native margin. Historical tiers, liquidation execution, queue and missing marks remain unresolved. No measured engineering savings; avoids second engine and optimizer for simple cases. No PRD edit, no Dot message, no real trading.
