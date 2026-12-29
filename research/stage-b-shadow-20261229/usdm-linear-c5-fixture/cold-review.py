#!/usr/bin/env python3
"""Independent closed synthetic DB readback; no original adapter import, no ledger replay."""
import hashlib,json,sqlite3
from fractions import Fraction as F
from pathlib import Path
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def can(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)
def dig(o):return sha(can(o).encode())
N=0
def ck(k,v):
 global N
 if not v:raise AssertionError(k)
 N+=1
z=json.loads((R/"synthetic-economic-result.json").read_text());pins=json.loads((R/"source-pins.json").read_text())
for n,x in pins["exact_files"].items():ck("source bytes",sha((R/"df_fr_c"/n).read_bytes())==x["sha256"])
names={"long-pos":(1,1),"long-neg":(1,-1),"short-pos":(-1,1),"short-neg":(-1,-1)}
ck("result scope",z["status"]=="PASS_FIXED_SYNTHETIC_USDM_SOURCE_BOUND_C5_LEDGER_ONLY" and set(z["cases"])==set(names))
ck("reported zero external",all(z[k]==0 for k in ("market_requests","real_orders","virtual_exchange_fills","frozen_reads")) and z["formal_qualification"]=="NOT_EVALUATED" and z["independent_financial_evidence"]=="NOT_ESTABLISHED")
for name,(sign,ratesign) in names.items():
 p=R/"actual"/(name+".sqlite");before=sha(p.read_bytes());q=z["cases"][name]
 with sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True) as d:
  ck("integrity",d.execute("pragma integrity_check").fetchall()==[("ok",)] and d.execute("pragma foreign_key_check").fetchall()==[])
  ck("C5 effect profile identity",d.execute("pragma application_id").fetchone()==(0x44464345,) and d.execute("pragma user_version").fetchone()==(1,))
  events=d.execute("select seq,event_id,payload,payload_sha256,receipt,reverse_of from events order by seq").fetchall()
  facts=d.execute("select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq").fetchall()
  ck("4 source+effect",len(events)==len(facts)==4)
  pos=json.loads(facts[1][2])["facts"];fund=json.loads(facts[2][2])["facts"];close=json.loads(facts[3][2])["facts"]
  signed=F(pos["quantity_base"]);entry=F(pos["entry_price"]);rate=F(fund["funding_rate"]);mark=F(fund["mark_price"]);idx=F(fund["index_price"]);settle=F(close["settlement_price"])
  ck("signed position and separate mark/index",signed==F(sign,10) and rate==F(ratesign,1000) and (entry,mark,idx,settle)==(1000,1100,900,1200))
  ck("schedule/position prior",fund["schedule_known_at"]<fund["funding_time"] and pos["position_event_time"]<=pos["position_available_at"]<fund["funding_time"])
  ck("publication after event",fund["mark_event_time"]==fund["funding_time"]<=min(fund["rate_available_at"],fund["mark_available_at"])<=max(fund["rate_available_at"],fund["mark_available_at"])<=fund["processing_time"])
  ck("close not fill",close["confirmed"]=="FIXED_ARTIFICIAL_SETTLEMENT_FACT_NO_FILL" and pos["confirmed"]=="FIXED_ARTIFICIAL_POSITION_FACT_NO_FILL" and close["event_time"]<=close["available_at"]<=close["processing_time"] and close["source_gap"] is False)
  n=-signed*mark*rate*100;pnl=signed*(settle-entry)*100;wrong=-signed*idx*rate*100
  ck("exact mark funding",n==q["funding_quote_cents"]==-11*sign*ratesign and wrong==q["incorrect_index_based_funding_quote_cents"]==-9*sign*ratesign and n!=wrong)
  ck("settlement PnL",pnl==q["realized_pnl_quote_cents"]==2000*sign)
  expected=(
   [("origin","PAPER",-100000),("wallet","PAPER",100000)],
   [("wallet","PAPER",-10010),("storage","PAPER",10000),("fee-sink","PAPER",10)],
   [("origin","PAPER",-n),("wallet","PAPER",n)],
   [("storage","PAPER",-10000),("origin","PAPER",-pnl),("wallet","PAPER",10000+pnl-12),("fee-sink","PAPER",12)])
  balance={}
  profile=None
  for i,(e,f,rows) in enumerate(zip(events,facts,expected),1):
   eseq,eid,ep,eh,er,rev=e;fseq,fid,fp,fh,fr,link=f;ep,fp,er,fr=map(json.loads,(ep,fp,er,fr))
   ck("source/effect order and link",eseq==fseq==i and eid==link==fp["target_event"] and eh==fp["target_sha256"] and rev is None)
   ck("canonical independent digest",eh==dig(ep) and fh==dig(fp))
   ck("scope and no orders",er["real_orders"]==fr["real_orders"]==0 and er["real_funds"] is fr["real_funds"] is False and fp["study"]=="SYNTHETIC_USDM_LINEAR_PERPETUAL_REFERENCE_ONLY")
   if profile is None:profile=fp["profile_id"]
   ck("profile unique source bound",fp["profile_id"]==profile and fp["product"]["kind"]=="LINEAR_USDT_PERPETUAL")
   got=d.execute("select mock_account,unit,delta from postings where event_id=? order by ordinal",(eid,)).fetchall()
   ck("literal independent postings",got==rows and sum(x[2] for x in got)==0)
   for a,u,v in got:balance[(a,u)]=balance.get((a,u),0)+v
   if i==2:ck("reserve transfer not expense",balance[("storage","PAPER")]==10000 and balance[("wallet","PAPER")]==89990 and balance[("wallet","PAPER")]+balance[("storage","PAPER")]==99990)
   if i==3:
    ck("funding cash only",balance[("wallet","PAPER")]==89990+n and balance[("storage","PAPER")]==10000 and balance[("fee-sink","PAPER")]==10)
    eq=F(balance[("wallet","PAPER")]+balance[("storage","PAPER")],100)+signed*(mark-entry)
    risk=q["position_mark_risk"]
    ck("mark equity exact",F(risk["hypothetical_equity_quote"])==eq and F(risk["assumed_maintenance_quote"])==abs(signed)*mark*F(1,200))
  actual={(a,u):v for a,u,v in d.execute("select mock_account,unit,amount from balances") if v}
  ck("all projection ticks",actual=={k:v for k,v in balance.items() if v})
  ck("final money conservation",q["final"]["cash_quote_cents"]==balance[("wallet","PAPER")]==99978+n+pnl and q["final"]["fees_quote_cents"]==balance[("fee-sink","PAPER")]==22 and balance[("storage","PAPER")]==0 and sum(actual.values())==0)
 ck("no db writes",sha(p.read_bytes())==before)
ck("author rejection trace",len(z["negative_controls"])==12 and all(a["no_effect"] is True for a in z["negative_controls"]))
print(json.dumps({"status":"PASS_SCOPED_INDEPENDENT_SYNTHETIC_USDM_C5_READONLY","checks":N,"cases":4,"source_facts":16,"ledger_events":16,"postings":44,"source_db_unchanged":True,"lifecycle_replay":0,"market_requests":0,"real_orders":0,"virtual_exchange_fills":0,"frozen_reads":0,"finance_evidence":"NOT_ESTABLISHED","scope":"Only synthetic source-bound mark funding and assumed margin/fee/settlement; no venue fills, actual rates, liquidation, formal deployment. Failed control no-effect traced from author assertions and final exact DB, not independently rerun."},sort_keys=True))

