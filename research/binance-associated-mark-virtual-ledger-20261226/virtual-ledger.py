"""Bounded L1 virtual funding-only ledger using actual official associated marks.
No exchange account, trading, executable strategy, margin or fee model.
"""
import argparse,hashlib,json,os,sqlite3,stat
from decimal import Decimal,localcontext
from pathlib import Path
PIN="725c75a01937c9f43fa5afae9d8a1637bb5185f84b445bfa982d3a0f69132072"
SCALES=(1000,10000,100000,1000000)
def run(source,database):
 raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
 records=json.loads(raw);assert len(records)==90
 events={}
 for x in records:
  assert x["symbol"]=="BTCUSDT" and x["rateType"]=="Regular"
  t=x["fundingTime"];r=Decimal(x["fundingRate"]);m=Decimal(x["markPrice"])
  assert type(t)is int and t not in events and r.is_finite() and m.is_finite() and m>0
  events[t]=(r,m)
 first=events[min(events)][1]
 if not database.exists():
  fd=os.open(database,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
 assert stat.S_IMODE(database.stat().st_mode)==0o600
 db=sqlite3.connect(database);db.execute("pragma synchronous=FULL")
 db.execute("create table if not exists funding(source_sha text,virtual_scale integer,sign integer,event_ms integer,qty text,rate text,mark text,cashflow text, primary key(source_sha,virtual_scale,sign,event_ms))")
 db.commit();added=replayed=0;summary=[]
 with localcontext() as ctx:
  ctx.prec=50
  for scale in SCALES:
   # Illustrative unit count only, not a tradable-position recommendation or market capacity.
   qty=Decimal(scale)/first
   for sign in (-1,1):
    expected=Decimal(0)
    for t,(r,m) in sorted(events.items()):
     flow=-Decimal(sign)*qty*m*r;expected+=flow
     row=(PIN,scale,sign,t,str(qty),str(r),str(m),str(flow))
     old=db.execute("select * from funding where source_sha=? and virtual_scale=? and sign=? and event_ms=?",row[:4]).fetchone()
     if old is not None:assert old==row;replayed+=1
     else:db.execute("insert into funding values(?,?,?,?,?,?,?,?)",row);added+=1
    actual=sum((Decimal(x[0]) for x in db.execute("select cashflow from funding where source_sha=? and virtual_scale=? and sign=? order by event_ms",(PIN,scale,sign))),Decimal(0))
    assert expected==actual
    summary.append({"virtual_initial_nominal_scale":scale,"sign":sign,"events":90,"hypothetical_funding_cashflow_quote":str(actual.quantize(Decimal(".000001"))),"not_full_account_nav":True})
  db.commit()
  count=db.execute("select count(*) from funding where source_sha=?",(PIN,)).fetchone()[0]
  assert count==720 and db.execute("pragma integrity_check").fetchone()==("ok",)
  for scale in SCALES:
   rows=db.execute("select event_ms,sign,cashflow from funding where source_sha=? and virtual_scale=? order by event_ms,sign",(PIN,scale)).fetchall()
   assert all(Decimal(a[2])+Decimal(b[2])==0 and a[0]==b[0] for a,b in zip(rows[::2],rows[1::2]))
 db.close()
 return {"source_sha256":PIN,"new_posts":added,"duplicate_requests_no_new_effect":replayed,"durable_posts":count,"scenarios":summary,"reconciliation":"PASS","real_orders":0,"raw_rows_public":0,"scope":"L1 funding-only hypothetical fixed quantities; no fill, trading strategy, margin/liquidation, fees/slippage, or complete risk ledger"}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("source");p.add_argument("database");a=p.parse_args();print(json.dumps(run(Path(a.source),Path(a.database)),indent=2,sort_keys=True))
