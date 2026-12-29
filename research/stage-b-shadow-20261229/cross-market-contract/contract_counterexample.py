import copy,hashlib,json
from pathlib import Path
from df_fr_runtime import portfolio_target as P
from fractions import Fraction as F
x=P.profile(True);assert P.expression(x)==x
bad=copy.deepcopy(x);bad["targets"][0]["risk_weights"]=["1/2","-1/4"]
try:
 P.expression(bad)
except Exception as e:
 assert str(e)=="PORTFOLIO_RATIONAL",(type(e).__name__,str(e))
else:raise AssertionError("SIGNED_PORTFOLIO_WRONGLY_ACCEPTED")
# Synthetic counterexample from independent contract arithmetic; no price source or run.
entry=F(20000);exit=F(25000);contracts=2;face=F(100);rate=F(1,1000)
inverse_pnl=contracts*face*(1/entry-1/exit)
inverse_funding=-contracts*face/exit*rate
assert inverse_pnl==F(1,500) and inverse_funding==-F(1,125000)
# 2 contracts represent 200 USD face; not 2 BTC. Inverse BTC PnL at exit valuation=50 USD.
assert inverse_pnl*exit==50 and contracts*face==200 and contracts*exit==50000
print(json.dumps({"status":"PASS_SCOPED_SYNTHETIC_CONTRACT_COUNTEREXAMPLE","prior_portfolio_positive_control":1,"signed_weight_rejected":"PORTFOLIO_RATIONAL","inverse_unit_checks":4,"source_sha256":hashlib.sha256(Path(P.__file__).read_bytes()).hexdigest(),"economic_scoring_runs":0,"network_calls":0,"market_data_reads":0,"real_orders":0}))

