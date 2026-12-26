"""Fixed two-asset source coverage accounting, not strategy labeling or OOS."""
import datetime as dt,json,hashlib,math,collections,statistics
from decimal import Decimal as D
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/"kraken-annual-private";H=3600000
start=int(dt.datetime(2025,12,26,tzinfo=dt.timezone.utc).timestamp()*1000);end=start+365*24*H
expected=set(range(start,end,H));manifest=json.loads((R/"manifest.json").read_bytes())
def read(e):
 b=(R/e["file"]).read_bytes();assert hashlib.sha256(b).hexdigest()==e["sha256"];return json.loads(b,parse_float=D)
def ts(x):return int(dt.datetime.fromisoformat(x.replace("Z","+00:00")).timestamp()*1000)
out=[];missing_sets=[]
for asset in ("PF_XBTUSD","PF_ETHUSD"):
 streams={}
 for kind in ("trade","mark","spot"):
  rows={}
  for e in manifest:
   if e["symbol"]==asset and e["kind"]==kind:
    j=read(e);assert len(j["candles"])==e["rows"]
    for x in j["candles"]:
     t=x["time"];assert t not in rows and t in expected
     o,h,l,c,v=map(D,[x["open"],x["high"],x["low"],x["close"],x["volume"]])
     assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0
     rows[t]=x
  streams[kind]=rows
 if asset=="PF_XBTUSD":
  raw=(P/"kraken-pf-xbt-funding-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="7414ce444770df74ee84a6084f129142fa0853ece4a4ac5774da3a2ff9600495";f=json.loads(raw,parse_float=D)
 else:
  e=next(x for x in manifest if x["symbol"]==asset and x["kind"]=="funding");f=read(e)
 assert f["result"]=="success";fund={}
 for x in f["rates"]:
  t=ts(x["timestamp"])
  if t not in expected:continue
  assert t not in fund and D(x["fundingRate"]).is_finite() and D(x["relativeFundingRate"]).is_finite();fund[t]=x
 missing=expected-set(fund);missing_sets.append(missing)
 valid_days=0;labels=collections.Counter();zero_volume=0;missing_daily=0;funding_days=collections.Counter();spot_ref_error=[]
 q=streams["trade"]
 for day in range(365):
  t=[start+(day*24+i)*H for i in range(24)]
  if all(i in q for i in t):
   if all(D(q[i]["volume"])>0 for i in t):
    valid_days+=1
    ret=math.log(float(D(q[t[-1]]["close"])/D(q[t[0]]["open"])))
    hr=[math.log(float(D(q[i]["close"])/D(q[i]["open"]))) for i in t]
    rv=math.sqrt(sum(v*v for v in hr))
    for label,yes in (("bull",ret>=.01),("bear",ret<=-.01),("range",abs(ret)<=.005),("high_vol",rv>=.03),("low_vol",rv<=.01),("jump",max(map(abs,hr))>=.02)):
     labels[label]+=yes
   else:zero_volume+=sum(D(q[i]["volume"])==0 for i in t)
  else:missing_daily+=1
  if all(i in fund for i in t):
   a=[D(fund[i]["fundingRate"]) for i in t]
   funding_days["complete"]+=1
   funding_days["positive_present"]+=any(x>0 for x in a)
   funding_days["negative_present"]+=any(x<0 for x in a)
  else:funding_days["incomplete"]+=1
 for i in sorted(expected&set(fund)&set(streams["spot"])):
  x=fund[i];rel=D(x["relativeFundingRate"]);ab=D(x["fundingRate"])
  if rel:spot_ref_error.append(abs(ab/rel/D(streams["spot"][i]["open"])-1)*10000)
 # Actual week overlap retained on BTC, not assumed unchanged.
 week_equal={}
 if asset=="PF_XBTUSD":
  for k in streams:
   w=json.loads((P/f"kraken-pf-xbt-{k}-week-private.json").read_bytes(),parse_float=D)
   week_equal[k]=sum(streams[k].get(x["time"])==x for x in w["candles"])
 out.append({"symbol":asset,"chart_rows":{k:len(v) for k,v in streams.items()},"funding_rows":len(fund),"funding_missing_hours":len(missing),"positive_volume_complete_days":valid_days,"zero_trade_volume_hours":zero_volume,"missing_trade_days":missing_daily,"fixed_regime_days":dict(labels),"all_preregistered_price_regime_minima_met":all(labels[k]>=v for k,v in {"bull":5,"bear":5,"range":5,"high_vol":5,"low_vol":5,"jump":2}.items()),"funding_days":dict(funding_days),"funding_sign_minima_met":funding_days["positive_present"]>=5 and funding_days["negative_present"]>=5,"spot_implied_reference_error_median_bps":float(statistics.median(spot_ref_error)),"spot_implied_reference_error_max_bps":float(max(spot_ref_error)),"week_independent_query_exact_field_matches":week_equal,"notional_volume_tier":"UNKNOWN_VOLUME_UNIT_NOT_EXPLICIT_IN_CHART_CONTRACT","historical_queue_depth":"HOLD_SEPARATE_SOURCE"})
j={"status":"L1_ACTUAL_OFFICIAL_TWO_ASSET_YEAR_COVERAGE","period_hours":8760,"period_days":365,"actual_chart_rows_total":sum(sum(x["chart_rows"].values()) for x in out),"actual_funding_rows_total":sum(x["funding_rows"] for x in out),"same_missing_funding_hours":len(missing_sets[0]&missing_sets[1]),"asset_results":out,"source_manifest_sha256":hashlib.sha256((R/"manifest.json").read_bytes()).hexdigest(),"formal_stage_A":"HOLD","raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Two actual official linear perpetual quote/trade/mark hour streams; complete chart retrieval and fixed retrospective regime counts. Funding gaps not synthesized; volume units and true historical book depth separate; rule version/publication truth and independent untouched OOS not established. No execution result."}
(P/"kraken-annual-coverage-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2));print(json.dumps(j,sort_keys=True,indent=2))
