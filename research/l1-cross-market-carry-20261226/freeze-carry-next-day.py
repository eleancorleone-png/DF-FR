"""Prior-only empirical median predictions for one fixed future UTC day."""
import json,datetime as dt,statistics,hashlib,importlib.util,math
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
def imp(n,f):
 s=importlib.util.spec_from_file_location(n,P/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=imp("carry","carry-proxy-study.py");C=imp("component","carry-day-components.py")
target_start=dt.datetime(2026,12,27,tzinfo=dt.timezone.utc)
target_end=target_start+dt.timedelta(days=1)
assert dt.datetime.now(dt.timezone.utc)<target_start
out={}
for a,coin in enumerate(M.M.ASSETS):
 samples=[];skipped=0
 for d in range(365):
  day=M.td[d];sp=M.spot[a][M.sidx[day]];pp=M.pdaily[a]
  if sp[2]<=0 or any(pp[i][2]<=0 for i in range(d*24,(d+1)*24)):
   skipped+=1;continue
  row=C.calc(str(sp[0]),str(sp[1]),str(pp[d*24][0]),str(pp[(d+1)*24-1][1]),[(str(pp[i-1][1]),str(pp[i][3])) for i in range(d*24+1,(d+1)*24)])
  samples.append(row)
 vals={}
 for k in ("basis","funding","gross","net4_5bp","net10bp"):
  v=sorted(D(x[k]) for x in samples)
  vals[k]={"median":str(statistics.median(v)),"empirical_p10":str(v[math.floor((len(v)-1)*.1)]),"empirical_p90":str(v[math.ceil((len(v)-1)*.9)]),"positive_count":sum(x>0 for x in v)}
 out[coin]={"prior_days":len(samples),"excluded_zero_volume_days":skipped,"forecasts":vals}
freeze={"status":"FROZEN_BEFORE_TARGET","created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"target_start_utc":target_start.isoformat(),"target_end_utc":target_end.isoformat(),"prior_source":"Fixed prior overlapping Kraken daily and TikTape hourly 2025-11 through 2026-10; reused exploratory source, no true fills.","predictions":out,"protocol":"Pure fixed daily gross and fee-sensitive proxy component score, same 0.5 gross virtual exposure, 23 after-entry funding events, current fee assumptions not actual. No position executed; one day is not a carry policy holding-time rule."}
p=P/"carry-next-day-20261227-private.json"
with p.open("x") as f:json.dump(freeze,f,sort_keys=True,indent=2)
print("frozen",hashlib.sha256(p.read_bytes()).hexdigest(),"prior counts",[out[x]["prior_days"] for x in out])
