#!/usr/bin/env python3
"""Artificial-only mechanism and accounting controls."""
import sys,hashlib,importlib.util,json,datetime,math
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]);assert hashlib.sha256(p.read_bytes()).hexdigest()=="76716fe61c73cacf16af0e2c458f790dc7d14d2fbd05e0c369bfe5b1f6fe7be6"
s=importlib.util.spec_from_file_location("za_fixed",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
checks=[]
def check(k,ok):assert ok,k;checks.append(k)
s=m.Signal()
for i in range(40):
 q=s.update(.01+.001*(i%3));check("WARMUP_"+str(i+1),not q[0] and not s.active)
q=s.update(.012)
check("ENTRY_AFTER_WARMUP",q[0] and q[2] and s.active and s.trailing is not None)
trail=s.trailing;s.update(.011)
check("TRAIL_MONOTONE",s.trailing>=trail)
q=s.update(-.6)
check("EXIT_PRIORITY_NO_SAME_CLOSE_ENTRY",q[3] and not q[2] and not s.active and s.trailing is None)
q=s.update(math.nan);check("MISSING_RESETS_WITHOUT_FILL",not q[0] and s.n==0 and not s.active)
for i in range(40):q=s.update(.01+.001*(i%3))
check("MISSING_REWARM_REQUIRED",not q[0])
check("MISSING_SENTINELS",math.isnan(m.val("-99.99",True)) and math.isnan(m.val("-999",True)))
try:m.val("-99.99",False)
except ValueError:checks.append("MISSING_RF_REFUSED")
else:raise AssertionError("MISSING_RF_REFUSED")
class Stub:
 def __init__(self,ok,v):self.ok=ok;self.v=v
 def update(self,r):return self.ok,self.v,False,False
w,ew,n,*_=m.targets([Stub(True,.01),Stub(True,0.),Stub(False,0.)],[0,0,0])
check("N_INCLUDES_INACTIVE_ELIGIBLE",n==2 and np.allclose(w,[.75,0,0]) and np.allclose(ew,[.5,.5,0]))
w,ew,n,en,ex,cap=m.targets([Stub(True,1e-5) for _ in range(48)],[0]*48)
check("LEVERAGE_CAP",cap and abs(w.sum()-2)<1e-12 and n==48)
acc=m.Account(2);acc.step(np.array([1.5,0]),np.array([.02,math.nan]),.001)
check("BORROW_AND_UNHELD_MISSING",acc.hold is None and abs(acc.gross[0]-.0295)<1e-12 and acc.cash==[-.5] and acc.max_conservation<1e-12)
check("FIRST_ENTRY_L1",acc.l1[0]==1.5)
drift=acc.drift.copy();acc.step(np.array([1.,0]),np.array([0.,math.nan]),.001)
check("DRIFT_L1",abs(acc.l1[1]-abs(1-drift[0]))<1e-12)
acc.step(np.array([1.,0]),np.array([math.nan,0]),.001)
check("HELD_MISSING_HOLD",acc.hold["reason"]=="HELD_RETURN_UNKNOWN" and len(acc.gross)==2)
acc.step(np.array([0.,0]),np.array([0.,0]),.001)
check("NO_RESTART_OR_SPLICING",len(acc.gross)==2)
date0=datetime.date(2000,1,1);dates=[int((date0+datetime.timedelta(days=j)).strftime("%Y%m%d")) for j in range(100)]
x=np.array([[.005+.001*((i+j)%5) for j in range(48)] for i in range(100)]);mrf=np.tile([.005,.001],(100,1))
a=m.run(dates,x,mrf)
check("COMPLETE_SYNTHETIC_48",a["status"]=="HISTORICAL_PORTFOLIO_MECHANISM_SCOPED" and a["scheduled_evaluation_sessions"]==59 and a["evaluation_first_date"]==dates[41] and a["arms"]["trend"]["costs"]["0"]["sessions"]==59)
check("CASH_SHARPE_UNDEFINED",a["arms"]["cash"]["costs"]["25"]["sharpe_excess_252"] is None)
check("FIXED_COST_MONOTONIC",all(a["arms"]["trend"]["costs"][str(i)]["cagr_calendar"]>=a["arms"]["trend"]["costs"][str(j)]["cagr_calendar"] for i,j in zip(m.COSTS,m.COSTS[1:])))
changed=x.copy();changed[60,0]=math.nan
b=m.run(dates,changed,mrf)
check("PATH_HOLD_NO_PARTIAL_SCORE",b["status"]=="HOLD_TREND_PATH_UNKNOWN" and b["arms"]["trend"]["reason"]=="HELD_RETURN_UNKNOWN" and "costs" not in b["arms"]["trend"] and b["arms"]["market"]["status"]=="FULL_OBSERVED_MODEL_PATH")
st=[m.Signal() for _ in range(48)];st2=[m.Signal() for _ in range(48)]
for i in range(60):w=m.targets(st,x[i])[0];w2=m.targets(st2,changed[i])[0]
check("FUTURE_MUTATION_NO_TARGET_CHANGE",np.array_equal(w,w2))
try:m.parse_industry("Average Value Weighted Returns -- Daily\n,wrong\n")
except ValueError:checks.append("BAD_HEADER_REFUSED")
else:raise AssertionError("BAD_HEADER_REFUSED")
check("EXACT_48_LABELS",len(m.NAMES)==48 and len(set(m.NAMES))==48)
print(json.dumps({"status":"PASS_SYNTHETIC_PRE_SCORE_CONTROLS","count":len(checks),"checks":checks,"no_market_data":True},sort_keys=True))
