"""Fixed nonoverlapping relative-value mechanism diagnostics, not a strategy."""
import importlib.util, json, math, statistics, datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent
def imp(n,file):
 s=importlib.util.spec_from_file_location(n,P/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=imp("ticker","pair-proxy-study.py");K=imp("kraken","kraken-pair-transfer.py")
ds,_=M.load();kd,ks=K.unpack()
td=[dt.date(2025,11,1)+dt.timedelta(days=i) for i in range(365)]
def pair_daily(ds,dates,h):
 return {d:{"op":math.log(float(ds[1][i*h][0]/ds[0][i*h][0])),
            "cl":math.log(float(ds[1][(i+1)*h-1][1]/ds[0][(i+1)*h-1][1])),
            "valid":all(ds[a][j][2]>0 and (len(ds[a][j])!=4 or h!=1 or ds[a][j][3]>0) for a in (0,1) for j in range(i*h,(i+1)*h))} for i,d in enumerate(dates)}
series={"TikTape_perpetual":pair_daily(ds,td,24),"Kraken_spot":pair_daily(ks,kd,1)}
day=lambda s:dt.date.fromisoformat(s)
periods={"TikTape_perpetual":{"earlier":(day("2025-12-01"),day("2026-04-30")),"later":(day("2026-04-30"),day("2026-11-01"))},"Kraken_spot":{k:(day(a),day(b)) for k,(a,b) in K.PERIODS.items()}}
# Original source's 180-day boundary is derived from prior actual run, not reselected.
assert td[180]==day("2026-04-30")
def signal(x,d):
 hist=[x.get(d-dt.timedelta(days=n)) for n in range(30,0,-1)]
 if not all(y is not None and y["valid"] for y in hist):return None
 q=[y["cl"] for y in hist];s=statistics.pstdev(q)
 return (q[-1]-statistics.mean(q))/s if s else None
def outcome(x,d):
 end=d+dt.timedelta(days=6)
 if any(d+dt.timedelta(days=k) not in x for k in range(7)):return None
 return x[end]["cl"]-x[d]["op"]
def signs(x):return 1 if x>0 else (-1 if x<0 else 0)
def calc(x,a,b):
 d=a;s=[];grid=[];valid=0;eligible=0
 while d<b:
  z=signal(x,d)
  if z is not None:
   valid+=1
   if abs(z)>=2 and d+dt.timedelta(days=7)<=b:
    y=outcome(x,d)
    if y is not None:
     eligible+=1
     if not s or (d-s[-1][0]).days>=7:s.append((d,signs(z)*y))
  if (d-a).days%7==0 and d+dt.timedelta(days=7)<=b:
   y=outcome(x,d)
   if y is not None:grid.append(y)
  d+=dt.timedelta(days=1)
 vals=[r for _,r in s];n=len(vals)
 return {"valid_signal_days":valid,"extreme_days_with_complete_outcome":eligible,"nonoverlap_events":n,"positive_oriented":sum(v>0 for v in vals),"negative_oriented":sum(v<0 for v in vals),"mean_oriented_log_change":statistics.mean(vals) if n else None,"median_oriented_log_change":statistics.median(vals) if n else None,"mean_without_largest_positive":statistics.mean(sorted(vals)[:-1]) if n>1 else None,"unconditional_fixed_grid_n":len(grid),"unconditional_grid_mean_signed":statistics.mean(grid) if grid else None,"unconditional_grid_mean_abs":statistics.mean(map(abs,grid)) if grid else None,"not_independent_inference":True}
rows=[]
for k,x in series.items():
 for p,(a,b) in periods[k].items():
  r=calc(x,a,b);assert r==calc(x,a,b);rows.append({"source":k,"period":p,**r})
both=sorted(set(series["TikTape_perpetual"])&set(series["Kraken_spot"]))
valid=extreme_both=signal_sign_agree=outcome_sign_agree=0
for d in both:
 a,b=[signal(series[k],d) for k in series]
 if a is None or b is None:continue
 valid+=1
 if abs(a)>=2 and abs(b)>=2:
  ya,yb=[outcome(series[k],d) for k in series]
  if ya is None or yb is None:continue
  extreme_both+=1;signal_sign_agree+=signs(a)==signs(b);outcome_sign_agree+=signs(a*ya)==signs(b*yb)
j={"status":"L1_ACTUAL_RELATIVE_VALUE_MECHANISM_DIAGNOSTIC","results":rows,"shared_time_comparison":{"both_valid_days":valid,"both_extreme_complete_outcome_days":extreme_both,"signal_sign_agreement":signal_sign_agree,"oriented_outcome_sign_agreement":outcome_sign_agree,"overlapping_dates_are_not_independent_trials":True},"real_orders":0,"qualified_strategies":0,"raw_rows_public":0,"scope":"Fixed prior-only z and nonoverlapping seven-day relative log price outcomes, no fees/funding or execution; retrospective descriptive cohorts, low effective event counts, no inference of independence."}
(P/"regime-diagnostic.json").write_text(json.dumps(j,sort_keys=True,indent=2))
for r in rows:print(r['source'],r['period'],r['nonoverlap_events'],r['positive_oriented'],round(r['mean_oriented_log_change'],5) if r['mean_oriented_log_change'] is not None else None)
print(j["shared_time_comparison"])
