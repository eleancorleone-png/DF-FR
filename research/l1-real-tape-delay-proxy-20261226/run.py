"""Fixed historical tape replay proxy: no real accounts, no executable fill claim.
Source: Binance Vision (CC BY-NC-SA 4.0). Private input and ledger only.
"""
import argparse, csv, datetime as dt, decimal, hashlib, io, json, statistics, zipfile
from pathlib import Path
D=decimal.Decimal
PIN="0737ae1f13ec7f33177e711df06cc43cc64406c2a18929053aa29f248c33ea95"
BASE=int(dt.datetime(2026,12,20,tzinfo=dt.timezone.utc).timestamp())*10**6
DELAYS=(0,1,5,30)
FEES=(5,10,25)
QTY=D("0.001")
def run(source, ledger_path):
 raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
 probes=sorted((BASE+h*3600*10**6+d*10**6,h,d) for h in range(24) for d in DELAYS)
 matches={};idx=0;prev=-1;count=0
 with decimal.localcontext() as ctx:
  ctx.prec=40
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   assert len(z.namelist())==1
   with z.open(z.namelist()[0]) as f:
    for x in csv.reader(io.TextIOWrapper(f,encoding="utf8")):
     assert len(x)==8
     t=int(x[5]);p=D(x[1]);q=D(x[2]);count+=1
     assert t>=prev and p.is_finite() and p>0 and q.is_finite() and q>=0;prev=t
     # First recorded print at or later than decision+fixed fictional delay.
     while idx<len(probes) and probes[idx][0]<=t:
      target,h,d=probes[idx];matches[h,d]=(target,t,p,q,int(x[0]));idx+=1
  assert idx==96 and count==946860
  summaries=[];ledger=[]
  for d in DELAYS:
   waits=[];deviations=[];absdev=[];small=0
   for h in range(24):
    target,t,p,q,aid=matches[h,d];ref=matches[h,0][2];sign=1 if h%2==0 else -1
    assert t>=target
    waits.append((t-target)/1000)
    delta=D(sign)*(p/ref-1)*10000
    deviations.append(delta);absdev.append(abs(delta));small+=q<QTY
   for fee in FEES:
    cash=D(0);position=D(0);gross=D(0);cost=D(0)
    for h in range(24):
     target,t,p,q,aid=matches[h,d];sign=1 if h%2==0 else -1
     flow=-sign*QTY*p;charge=QTY*p*D(fee)/10000
     cash+=flow-charge;gross+=flow;cost+=charge;position+=sign*QTY
     assert position in (D(0),QTY)
     ledger.append({"hypothetical_delay_seconds":d,"fee_bps_per_side_assumed":fee,"hour":h,"decision_us":BASE+h*3600*10**6,"earliest_us":target,"observed_print_us":t,"agg_trade_id":aid,"side_sign":sign,"qty":str(QTY),"proxy_price":str(p),"cashflow":str(flow-charge),"position":str(position)})
    assert position==0 and cash==gross-cost
    fmt=lambda x:str(x.quantize(D(".00000001")))
    summaries.append({"delay_s":d,"assumed_fee_bps_per_side":fee,"hypothetical_posts":24,"round_trip_pairs":12,"proxy_gross_cashflow":fmt(gross),"assumed_fees":fmt(cost),"proxy_net_cashflow":fmt(cash),"flat_at_end":True,"median_wait_after_target_ms":statistics.median(waits),"max_wait_after_target_ms":max(waits),"median_abs_price_deviation_bps_vs_0s":fmt(statistics.median(absdev)),"mean_signed_adverse_deviation_bps_vs_0s":fmt(sum(deviations)/len(deviations)),"max_abs_deviation_bps_vs_0s":fmt(max(absdev)),"tape_print_qty_below_hypothetical_qty_count":small})
  # Private result only: not an executable order plan, raw price timestamps never printed.
  ledger_path.write_text(json.dumps(ledger,separators=(",",":"))+"\n")
  b=ledger_path.read_bytes()
  return {"id":"L1_REAL_TAPE_DELAY_PROXY","source_sha256":PIN,"actual_aggregate_records_consumed":count,"distinct_timing_probes":len(matches),"virtual_ledger_posts":len(ledger),"private_ledger_sha256":hashlib.sha256(b).hexdigest(),"scenarios":summaries,"raw_rows_public":0,"orders_real":0,"scope":"fixed hourly synthetic long/flat schedule on actual historical printed trades, fictional delay and fees; not actual fills, liquidity capacity, investment signal or independent alpha evidence"}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("ledger");p=a.parse_args()
 print(json.dumps(run(Path(p.source),Path(p.ledger)),indent=2,sort_keys=True))
