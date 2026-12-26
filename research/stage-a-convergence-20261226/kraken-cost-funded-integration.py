"""L1 integrated actual price/reference/rate source, prior cost envelope, virtual price proxies only."""
import datetime as dt,hashlib,json,math,sqlite3,statistics
from decimal import Decimal as D,getcontext,ROUND_FLOOR,ROUND_CEILING
from fractions import Fraction as F
from pathlib import Path
getcontext().prec=44
P=Path(__file__).resolve().parent;R=P/"kraken-annual-private"
H=3600000;START=int(dt.datetime(2026,9,10,tzinfo=dt.timezone.utc).timestamp()*1000);END=START+336*H
SIZES=[(D(1000),"1k"),(D(10000),"10k"),(D(100000),"100k"),(D(1000000),"1m")]
POLICIES=("trend","reversion","static","cash")
CAPS=(1000,10000,100000,1000000)
SPECS={"PF_XBTUSD":(D(".0001"),D(1)),"PF_ETHUSD":(D(".001"),D(".1"))}
PIN="9e1cab3b2a128573f9cfcf40e6888cbf148051b24e8e7681d44a3d72a84c33f2"
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def load(a):
 m=json.loads((R/"manifest.json").read_bytes());out={}
 for kind in ("trade","mark"):
  d={}
  for x in m:
   if x["symbol"]==a and x["kind"]==kind:
    b=(R/x["file"]).read_bytes();assert sha(b)==x["sha256"]
    for r in json.loads(b,parse_float=D)["candles"]:
     if START-2*H<=r["time"]<END:
      assert r["time"] not in d;d[r["time"]]=r
  out[kind]=d
 if a=="PF_XBTUSD":
  p=P/"kraken-pf-xbt-funding-private.json";b=p.read_bytes();assert sha(b)=="7414ce444770df74ee84a6084f129142fa0853ece4a4ac5774da3a2ff9600495"
 else:
  e=next(x for x in m if x["symbol"]==a and x["kind"]=="funding");b=(R/e["file"]).read_bytes();assert sha(b)==e["sha256"]
 d={}
 for x in json.loads(b,parse_float=D)["rates"]:
  t=int(dt.datetime.fromisoformat(x["timestamp"].replace("Z","+00:00")).timestamp()*1000)
  if START<=t<END:assert t not in d;d[t]=D(x["fundingRate"])
 out["funding"]=d
 return out
def post(db,case,t,kind,payload):
 s=canon(payload);v=db.execute("select body from e where c=? and t=? and k=?",(case,t,kind)).fetchone()
 if v is not None:
  assert v==(s,);return False
 db.execute("insert into e values(?,?,?,?)",(case,t,kind,s));return True
def run(db,a,data,cost,cap,mode,pol):
 t=list(range(START,END,H));case=f"{a}-{cap}-{mode}-{pol}"
 if not all(set(t)<=set(data[k]) for k in ("trade","mark","funding")) or not all(i in data["trade"] for i in (START-H,START-2*H)):
  return {"asset":a,"capital":cap,"mode":mode,"policy":pol,"status":"HOLD_DATA"},0,0,0
 lot,tick=SPECS[a];wallet=D(cap);qty=D(0);entry=None;fee=fund=cost_embedded=realized=turnover=D(0)
 prev_mark=D(data["mark"][START]["open"]);peak=D(cap);dd=D(0);new=dup=checks=orders=0
 f_cash=F(cap);f_qty=F(0);order_path=[];buckets={};risk_rejected=0;max_notional=D(0)
 for n,i in enumerate(t):
  op=D(data["trade"][i]["open"]);mark=D(data["mark"][i]["close"]);r=data["funding"][i];assert op>0 and mark>0 and r.is_finite()
  pre_equity=wallet+(qty*(prev_mark-entry) if qty else 0)
  if n==len(t)-1:desire=False
  elif n%4==0:
   c1=D(data["trade"][i-H]["close"]);c2=D(data["trade"][i-2*H]["close"])
   desire=(pol=="static" or (pol=="trend" and c1>c2) or (pol=="reversion" and c1<c2))
  else:desire=qty>0
  target=qty
  if desire and qty==0:
   nominal=(pre_equity*D(".5") if mode=="relative" else D(500))
   if nominal<=0 or nominal>pre_equity:target=D(0);risk_rejected+=1
   else:target=(nominal/op/lot).to_integral_value(rounding=ROUND_FLOOR)*lot
  elif not desire:target=D(0)
  delta=target-qty
  if delta:
   side="ask" if delta>0 else "bid"
   notional=abs(delta)*op
   size=next((label for top,label in SIZES if notional<=top),None)
   if size is None:
    risk_rejected+=1
    if qty:raise ValueError("TERMINAL_CLOSE_OUTSIDE_FROZEN_COST_SCOPE")
    target=qty;delta=D(0)
   else:
    slip=cost[(a,side,size)]/10000
    # Cost-to-mid object used as one adverse envelope relative to an actual
    # trade-open arrival proxy; no claim that trade open equals midpoint.
    px0=op*(1+slip) if delta>0 else op*(1-slip)
    px=(px0/tick).to_integral_value(rounding=ROUND_CEILING if delta>0 else ROUND_FLOOR)*tick
    tf=abs(delta)*px*D(".0005")
    if delta>0 and abs(delta)*px+tf>pre_equity:
     target=qty;delta=D(0);risk_rejected+=1
    else:
     if qty:
      assert target==0 and delta==-qty
      rp=qty*(px-entry);wallet+=rp;realized+=rp;entry=None
     else:assert delta>0;entry=px
     wallet-=tf;fee+=tf;cost_embedded+=abs(delta)*abs(px-op);turnover+=abs(delta)*px;max_notional=max(max_notional,notional)
     f_cash-=F(delta)*F(px)+F(tf);f_qty=F(target)
     qty=target;orders+=1;buckets[size]=buckets.get(size,0)+1
     order_path.append((i,str(delta),str(px),size))
     if post(db,case,i,"PRICE_PROXY",{"qty":str(delta),"arrival_trade_open":str(op),"proxy_price":str(px),"taker_fee_scenario":str(tf),"cost_state":"FROZEN_EARLIER_ENVELOPE","bucket":size,"fill_truth":"UNKNOWN"}):new+=1
     else:dup+=1
     checks+=1
  v=-qty*r;fund+=v;wallet+=v;f_cash+=-f_qty*F(r)
  if post(db,case,i,"FUNDING",{"qty":str(qty),"official_absolute_rate":str(r),"actual_virtual_cash":str(v),"period_minutes":60}):new+=1
  else:dup+=1
  nav=wallet+(qty*(mark-entry) if qty else 0)
  assert abs(F(nav)-(f_cash+f_qty*F(mark)))<F("1e-23")
  assert abs(nav-(D(cap)+realized+(qty*(mark-entry) if qty else 0)-fee+fund))<D("1e-23")
  checks+=2
  if nav<=0 or qty*mark>nav:
   raise ValueError("SAMPLED_RISK_BOUNDARY")
  peak=max(peak,nav);dd=max(dd,(peak-nav)/peak);prev_mark=mark
 assert qty==0 and entry is None
 assert abs(wallet-(D(cap)+realized-fee+fund))<D("1e-23")
 return {"asset":a,"capital":cap,"mode":mode,"policy":pol,"status":"L1_PRICE_PROXY_COMPLETE","proxy_order_count":orders,"confirmed_actual_fills":"UNKNOWN","total_order_notional_over_cap":float(turnover/D(cap)),"maximum_arrival_notional":float(max_notional),"fee_over_cap":float(fee/D(cap)),"funding_over_cap":float(fund/D(cap)),"embedded_cost_over_cap":float(cost_embedded/D(cap)),"realized_price_proxy_pnl_over_cap":float(realized/D(cap)),"net_return_proxy":float((wallet-D(cap))/D(cap)),"sampled_mark_drawdown":float(dd),"risk_rejected_count":risk_rejected,"size_buckets":buckets,"order_path_digest":sha(canon(order_path).encode())},new,dup,checks
def main():
 b=(P/"analytics-calibration-fixed.json").read_bytes();assert sha(b)==PIN
 cost={(x["asset"],x["side"],x["usd_size"]):D(x["p95_cost_envelope_bps"]) for x in json.loads(b)["calibration_arms"]}
 dbp=P/"integrated-cost-ledger-private.sqlite";assert not dbp.exists();db=sqlite3.connect(dbp);db.execute("create table e(c text,t integer,k text,body text,primary key(c,t,k))")
 data={a:load(a) for a in SPECS}
 def allrun():
  rows=[];new=dup=checks=0
  with db:
   for a,d in data.items():
    for cap in CAPS:
     for mode in ("relative","absolute"):
      for policy in POLICIES:
       r,n,y,c=run(db,a,d,cost,cap,mode,policy);rows.append(r);new+=n;dup+=y;checks+=c
  return rows,new,dup,checks
 x,n,d,c=allrun();y,n2,d2,c2=allrun();assert x==y and d==n2==0 and d2==n and c==c2
 assert db.execute("select count(*) from e").fetchone()==(n,);db.close()
 perms=[]
 for a in SPECS:
  for p in POLICIES:
   rs=[r for r in x if r["asset"]==a and r["policy"]==p and r["mode"]=="absolute"]
   if all(r["status"]=="L1_PRICE_PROXY_COMPLETE" for r in rs):perms.append({"asset":a,"policy":p,"absolute_size_path_digests":len(set(r["order_path_digest"] for r in rs))})
 j={"status":"L1_ACTUAL_INTEGRATED_COST_FUNDING_PRICE_PROXY","frozen_earlier_cost_sha256":PIN,"actual_cases":len(x),"complete":sum(r["status"]=="L1_PRICE_PROXY_COMPLETE" for r in x),"actual_ledger_events":n,"reopen_new":n2,"reopen_duplicates":d2,"independent_fraction_checks":c,"absolute_size_path_controls":perms,"results":x,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Two actual official historical asset streams; observed trade/mark prices, direct absolute funding, frozen earlier analytics cost envelope, uniform published standard fee scenario. Actual full virtual proxy accounting/reopen, no actual fill or historical margin, tier or queue truth. Disclosed cost validation window is not locked scientific strategy OOS."}
 (P/"integrated-cost-funding-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2));print(j["status"],j["actual_cases"],j["complete"],n,c,"dup",d2);print(perms)
if __name__=="__main__":main()
