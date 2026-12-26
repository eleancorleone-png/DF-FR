"""Fixed two-window official aggregate cost calibration. No actual fill or trading functions."""
import datetime as dt,json,hashlib,math,statistics,argparse
from decimal import Decimal as D,getcontext
from fractions import Fraction as F
from pathlib import Path
getcontext().prec=44
P=Path(__file__).resolve().parent
SIZES={"1k":"slippage1k","10k":"slippage10k","100k":"slippage100k","1m":"slippage1m"}
PERIOD={"calibration":("2026-07-10","2026-07-24"),"validation":("2026-09-10","2026-09-24")}
ASSETS=("PF_XBTUSD","PF_ETHUSD")
def sha(b):return hashlib.sha256(b).hexdigest()
def quant(v,p):
 return sorted(v)[math.ceil(len(v)*p)-1]
def load(label,asset):
 m=json.loads((P/"book-analytics-acquisition.json").read_bytes())
 r=next(x for x in m if x["period"]==label and x["asset"]==asset)
 raw=(P/r["file"]).read_bytes();assert sha(raw)==r["sha256"]
 j=json.loads(raw)["result"];times=j["timestamp"];a,b=PERIOD[label];st=int(dt.datetime.fromisoformat(a).replace(tzinfo=dt.timezone.utc).timestamp());en=int(dt.datetime.fromisoformat(b).replace(tzinfo=dt.timezone.utc).timestamp())
 assert times==list(range(st,en,3600)) and j["more"] is False
 d=j["data"];assert all(len(d[s][k])==len(times) for s in ("bid","ask") for k in ["bestPrice",*SIZES.values()])
 return r, times,d
def calc(label,asset):
 rec,times,d=load(label,asset)
 rows={};counts={};depth={"deep":set(),"shallow":set(),"middle":set(),"missing":set()};cross=0;checks=0;mono={"bid":0,"ask":0}
 for side in ("bid","ask"):
  for size in SIZES:rows[(side,size)]=[];counts[(side,size)]={"valid":0,"negative_incremental":0,"missing":0}
 for i,t in enumerate(times):
  day=dt.datetime.fromtimestamp(t,dt.timezone.utc).date().isoformat()
  bp,ap=d["bid"]["bestPrice"][i],d["ask"]["bestPrice"][i]
  if bp is None or ap is None or not 0<D(bp)<=D(ap):
   cross+=1;depth["missing"].add(day)
   for k in counts:counts[k]["missing"]+=1
   continue
  bid,ask=D(bp),D(ap);mid=(bid+ask)/2;results={}
  for side,best,sign in (("bid",bid,D(-1)),("ask",ask,D(1))):
   vals=[]
   for size,field in SIZES.items():
    v=d[side][field][i];k=(side,size)
    if v is None or not D(v)>0:counts[k]["missing"]+=1;continue
    vwap=D(v)
    spread=sign*(best-mid)/mid*10000
    incr=sign*(vwap-best)/mid*10000
    total=sign*(vwap-mid)/mid*10000
    assert abs(spread+incr-total)<D("1e-30")
    fm=(F(bid)+F(ask))/2;fs=F(sign)*(F(best)-fm)/fm*10000;fi=F(sign)*(F(vwap)-F(best))/fm*10000;ft=F(sign)*(F(vwap)-fm)/fm*10000
    assert fs+fi==ft and abs(F(total)-ft)<F("1e-30");checks+=1
    counts[k]["valid"]+=1;counts[k]["negative_incremental"]+=incr<0
    rows[k].append({"spread":spread,"incremental":incr,"total":total,"conservative":max(D(0),total)})
    results[(side,size)]=incr;vals.append(incr)
   if any(a>b for a,b in zip(vals,vals[1:])):mono[side]+=1
  if ("bid","100k") in results and ("ask","100k") in results:
   worst=max(D(0),results[("bid","100k")],results[("ask","100k")])
   depth["deep" if worst<=1 else "shallow" if worst>=2 else "middle"].add(day)
  else:depth["missing"].add(day)
 return rec,rows,counts,{k:len(v) for k,v in depth.items()},cross,checks,mono
def freeze():
 args=[]
 for a in ASSETS:
  rec,rows,c,dep,cross,checks,mono=calc("calibration",a)
  for (side,size),r in rows.items():
   key=(side,size);v=[x["conservative"] for x in r]
   assert len(v)>=300
   args.append({"asset":a,"side":side,"usd_size":size,"n":len(v),"p95_cost_envelope_bps":str(quant(v,.95)),"median_cost_bps":str(statistics.median(v)),"negative_incremental":c[key]["negative_incremental"],"source_sha256":rec["sha256"]})
  print(a,"calibration valid source",rec["rows"],"depth days",dep,"checks",checks)
 j={"status":"FROZEN_EARLIER_CALIBRATION_ONLY","calibration_arms":args,"quantile":"nearest rank ceil(0.95*n); clamp total cost only for conservative envelope, retain observed signed increments","validation_read_by_program":False,"raw_rows_public":0,"real_orders":0}
 with (P/"analytics-calibration-fixed.json").open("x") as f:json.dump(j,f,sort_keys=True,indent=2)
 print("calibration frozen digest",sha((P/"analytics-calibration-fixed.json").read_bytes()))
def validate(pin):
 raw=(P/"analytics-calibration-fixed.json").read_bytes();assert sha(raw)==pin
 frozen=json.loads(raw);lookup={(x["asset"],x["side"],x["usd_size"]):x for x in frozen["calibration_arms"]}
 out=[];depths={};all_checks=0;source_recs={}
 for a in ASSETS:
  ar,_,_,ad,ac,ach,am=calc("calibration",a)
  vr,rows,c,vd,vc,vch,vm=calc("validation",a)
  all_checks+=ach+vch;source_recs[a]={"calibration":ar["sha256"],"validation":vr["sha256"]}
  depths[a]={"calibration":ad,"validation":vd,"monotonic_size_violation_hours_calibration":am,"monotonic_size_violation_hours_validation":vm,"invalid_best_calibration":ac,"invalid_best_validation":vc}
  for (side,size),r in rows.items():
   base=lookup[(a,side,size)];assert base["source_sha256"]==ar["sha256"]
   v=[x["conservative"] for x in r];n=len(v);threshold=D(base["p95_cost_envelope_bps"]);cov=sum(x<=threshold for x in v)/n if n else None
   out.append({"asset":a,"side":side,"size":size,"valid_hours":n,"invalid_hours":336-n,"frozen_calibration_p95_bps":float(threshold),"validation_median_bps":float(statistics.median(v)) if n else None,"validation_p95_bps":float(quant(v,.95)) if n else None,"coverage":cov,"descriptive_90pct_target_met":n>=300 and cov>=.9,"negative_incremental_count":c[(side,size)]["negative_incremental"],"mean_spread_bps":float(statistics.mean(x["spread"] for x in r)) if n else None,"mean_incremental_bps":float(statistics.mean(x["incremental"] for x in r)) if n else None})
 j={"status":"L1_ACTUAL_OFFICIAL_BOOK_VWAP_TEMPORAL_HOLDOUT_DIAGNOSTIC","frozen_calibration_sha256":pin,"actual_source_time_buckets":1344,"independent_fraction_decomposition_checks":all_checks,"source_hashes":source_recs,"arms":out,"depth_state_day_counts":depths,"descriptive_coverage_arms_met":sum(x["descriptive_90pct_target_met"] for x in out),"arms_total":len(out),"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Actual official historical orderbook analytics time buckets, likely aggregated VWAP/quotes, price unit relation based on docs and observed values. Not raw historical order book, true fill, queue, market impact or independent formal M5/L3. Earlier calibration only; disjoint later retrospective diagnostic and no tuning on later outcomes."}
 (P/"analytics-validation-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2));print(j["status"],j["descriptive_coverage_arms_met"],j["arms_total"],all_checks)
 for x in out:print(x["asset"],x["side"],x["size"],round(x["frozen_calibration_p95_bps"],3),round(x["validation_p95_bps"],3),round(x["coverage"],3))
 print(depths)
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("mode",choices=["freeze","validate"]);a.add_argument("--pin");args=a.parse_args()
 if args.mode=="freeze":freeze()
 else:validate(args.pin)
