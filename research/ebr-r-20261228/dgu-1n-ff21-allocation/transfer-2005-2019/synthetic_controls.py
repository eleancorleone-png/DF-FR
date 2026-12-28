#!/usr/bin/env python3
"""Artificial-only DGU time-transfer controls; no real data."""
import sys,importlib.util,hashlib,json,math
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]);assert hashlib.sha256(p.read_bytes()).hexdigest()=="4f49742162717977eff9681336ea07f95ae2a973bdb697897ec05f1f707853c3"
s=importlib.util.spec_from_file_location("transfer",p);f=importlib.util.module_from_spec(s);s.loader.exec_module(f);m=f.old(Path(sys.argv[2]))
def forbidden(*a,**k):raise AssertionError("OLD_RUN_CALLED")
m.run=forbidden
checks=[]
def check(k,ok):assert ok,k;checks.append(k)
rng=np.random.default_rng(2026122817)
x=rng.normal(.006,.03,size=(300,1))+rng.normal(0,.02,size=(300,21))
rf=np.linspace(.001,.004,300)
r=f.run(m,x,rf)
check("TRANSFER_180_181_362",r["evaluation_months"]==180 and r["covariances"]==181 and r["qp_calls"]==362)
check("NET_PARITY_12",r["B_net_independent_aggregate_checks"]==12 and r["B_net_max_abs_difference"]<1e-12)
check("BOOTSTRAP_FIXED",r["bootstrap_draws"]==2000 and r["bootstrap_block_months"]==12 and r["bootstrap_seed"]==2026122817)
for k in ("min_c","g_min_c"):
 d=r["B_paired_net_differences"][k]
 a=r["lanes"]["B_total_return_cash_proxy"][k]["net_excess_proxy"];b=r["lanes"]["B_total_return_cash_proxy"]["equal"]["net_excess_proxy"]
 for q,key in [("mean","mean_month_fraction"),("ceq","ceq_month_fraction_gamma1"),("sharpe","sharpe_monthly")]:
  check(k+"_"+q,abs(d[q]["difference"]-(a[key]-b[key]))<1e-12 and d[q]["paired_circular_95_interval"][0]<=d[q]["paired_circular_95_interval"][1])
check("OLD_RUN_NEVER_CALLED",r["old_period_rerun"]==False)
check("EXACT_REPEAT_SYNTHETIC",r==f.run(m,x,rf))
ff=",Mkt-RF,SMB,HML,RF\n"+"".join(f"{t},2,0,0,1\n" for t in f.MONTHS)+"\nAnnual Factors:\n,Mkt-RF,SMB,HML,RF\n"
portfolio="Average Value Weighted Returns -- Monthly\n"+",".join(m.header25())+"\n"+"".join(str(t)+","+",".join(["2"]*20+["-99.99"]*5)+"\n" for t in f.MONTHS)+"\nAverage Equal Weighted Returns -- Monthly\n"
check("EXACT_300_MONTHS",len(f.rows_ff3(ff,m))==300 and len(f.rows_25(portfolio,m))==300)
check("LARGEST_SIZE_EXCLUDED",len(f.rows_25(portfolio,m)[f.MONTHS[0]])==20)
try:f.rows_ff3(ff.replace("201912,2,0,0,1\n",""),m)
except ValueError:checks.append("MISSING_MONTH_REFUSED")
else:raise AssertionError("MISSING_MONTH_REFUSED")
print(json.dumps({"status":"PASS_SYNTHETIC_TRANSFER_CONTROLS","count":len(checks),"checks":checks,"no_market_data":True},sort_keys=True))
