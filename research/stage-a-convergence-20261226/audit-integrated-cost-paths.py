"""Direct independent ledger reconstruction from committed records and fixed earlier cost source."""
import json,sqlite3,hashlib,math,collections
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
src=json.loads((P/"integrated-cost-funding-summary.json").read_bytes());db=sqlite3.connect(f"file:{P/'integrated-cost-ledger-private.sqlite'}?mode=ro",uri=True)
cal=json.loads((P/"analytics-calibration-fixed.json").read_bytes());cost={(x["asset"],x["side"],x["usd_size"]):F(x["p95_cost_envelope_bps"])/10000 for x in cal["calibration_arms"]}
spec={"PF_XBTUSD":(F(".0001"),F(1)),"PF_ETHUSD":(F(".001"),F(".1"))}
sizes={"1k":1000,"10k":10000,"100k":100000,"1m":1000000}
checks=0;positive=negative=zero=0;order_count=0;max_effect={}
for x in src["results"]:
 assert x["status"]=="L1_PRICE_PROXY_COMPLETE"
 a=x["asset"];cap=F(x["capital"]);case=f"{a}-{x['capital']}-{x['mode']}-{x['policy']}"
 rows=db.execute("select t,k,body from e where c=? order by t,case when k='PRICE_PROXY' then 0 else 1 end",(case,)).fetchall()
 qty=F(0);entry=None;realized=fees=funding=slip=turn=F(0);orders=0;fcount=0;path=[]
 for t,k,b in rows:
  j=json.loads(b)
  if k=="PRICE_PROXY":
   q=F(j["qty"]);op=F(j["arrival_trade_open"]);px=F(j["proxy_price"]);fee=F(j["taker_fee_scenario"]);size=j["bucket"];side="ask" if q>0 else "bid";lot,tick=spec[a]
   assert (q/lot).denominator==(px/tick).denominator==1 and abs(q)*op<=sizes[size]
   assert fee==abs(q)*px*F(".0005")
   target=op*(1+cost[(a,side,size)]) if q>0 else op*(1-cost[(a,side,size)])
   assert (px>=target and px-target<tick) if q>0 else (px<=target and target-px<tick)
   if qty:assert q==-qty;realized+=qty*(px-entry);qty=F(0);entry=None
   else:assert q>0;qty=q;entry=px
   fees+=fee;slip+=abs(q)*abs(px-op);turn+=abs(q)*px;orders+=1;checks+=4
   path.append([t,j["qty"],j["proxy_price"],size])
  else:
   assert k=="FUNDING" and F(j["qty"])==qty and j["period_minutes"]==60
   v=-qty*F(j["official_absolute_rate"]);assert v==F(j["actual_virtual_cash"]);funding+=v;fcount+=1;checks+=2
 assert qty==0 and entry is None and fcount==336 and orders==x["proxy_order_count"]
 net=realized-fees+funding
 for key,v in [("realized_price_proxy_pnl_over_cap",realized),("fee_over_cap",fees),("funding_over_cap",funding),("embedded_cost_over_cap",slip),("total_order_notional_over_cap",turn),("net_return_proxy",net)]:
  assert math.isclose(float(v/cap),x[key],rel_tol=1e-12,abs_tol=1e-12);checks+=1
 assert hashlib.sha256(json.dumps(path,sort_keys=True,separators=(",",":")).encode()).hexdigest()==x["order_path_digest"];checks+=1
 positive+=net>0;negative+=net<0;zero+=net==0;order_count+=orders
db.close()
r={"status":"L1_INDEPENDENT_DIRECT_COST_AND_FUNDING_LEDGER_RECONCILIATION","cases":len(src["results"]),"direct_checks":checks,"proxy_orders":order_count,"positive_proxy_cases":positive,"negative_proxy_cases":negative,"flat_proxy_cases":zero,"absolute_size_control_paths_exact":all(x["absolute_size_path_digests"]==1 for x in src["absolute_size_path_controls"]),"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Independent terminal realized PnL, declared fee, embedded frozen cost, absolute funding, lot/tick and path hash reconstruction; no actual fill or formal qualification."}
(P/"integrated-cost-funding-direct-audit.json").write_text(json.dumps(r,sort_keys=True,indent=2));print(r)
