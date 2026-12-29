#!/usr/bin/env python3
"""Fixed synthetic USD-M linear perpetual source-to-ledger adapter; no execution, no market input."""
import copy,hashlib,json,os,sqlite3
from pathlib import Path
from fractions import Fraction as Q
from df_fr_c import ledger_mock as L
from df_fr_c.mock_contract import (EFFECT_LEDGER_APP as APP,EFFECT_LEDGER_SCOPE as SCOPE,ContractError,need,sha,event_row,audit_prefix,event_disposition,transaction)
ROOT=Path(__file__).resolve().parent
STUDY="SYNTHETIC_USDM_LINEAR_PERPETUAL_REFERENCE_ONLY"
PRODUCT={"venue":"SYNTHETIC_BINANCE_USDM_REFERENCE","kind":"LINEAR_USDT_PERPETUAL","base":"SYNTHETIC_BASE","settle":"PAPER_SYNTHETIC_QUOTE_CENTS","qty_unit":"BASE_SIGNED","multiplier":"1","rule_status":"ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT"}
PRINCIPAL=Q(1000);QTY=Q(1,10);ENTRY=Q(1000);MARK=Q(1100);INDEX=Q(900);EXIT=Q(1200)
FEE_RATE=Q(1,1000);INITIAL_MARGIN=Q(1);MAINT_MARGIN=Q(1,200);BOUNDARY=10
CASES=((1,1),(1,-1),(-1,1),(-1,-1))
# PAPER is the existing fixed two-decimal artificial ledger unit. It is not an actual USDT asset.
def cents(q):
 n=Q(q)*100;need(n.denominator==1,"SYNTHETIC_QUOTE_PRECISION");return n.numerator
def q(x):
 need(type(x) is str and len(x)<=32,"FIXED_RATIONAL_TEXT")
 try:v=Q(x)
 except (ValueError,ZeroDivisionError):raise ContractError("FIXED_RATIONAL_TEXT") from None
 need(abs(v)<=10**9,"FIXED_RATIONAL_BOUND");return v
def text(n):
 need(type(n) is int and n>0,"POSITIVE_CENTS")
 return f"{n//100}.{n%100:02d}"
def lines(changes):
 return [L.line(a,"PAPER","credit" if d>0 else "debit",text(abs(d))) for a,d in changes if d]
def reserve_rule(wallet,qty,entry,fee_rate,im):
 # Distinguish refunded reservation (asset transfer) from charged fee.
 need(qty!=0 and entry>0 and 0<=fee_rate<1 and 0<im<=1,"SYNTHETIC_MARGIN_RULE")
 notional=abs(qty)*entry;reserve=notional*im;fee=notional*fee_rate
 need(wallet>=reserve+fee,"REFUSED_SYNTHETIC_MARGIN_CAPACITY")
 return reserve,fee
def risk_mark(wallet,reserve,qty,entry,mark,mm):
 need(mark>0 and reserve>=0 and mm>0 and mm<1,"SYNTHETIC_MARK_RISK_RULE")
 upnl=qty*(mark-entry);equity=wallet+reserve+upnl;maintenance=abs(qty)*mark*mm
 need(equity>maintenance,"HOLD_SYNTHETIC_MARGIN_RISK_NO_LIQUIDATION")
 return {"wallet_quote":str(wallet),"reserved_margin_quote":str(reserve),"unrealized_pnl_mark_quote":str(upnl),"hypothetical_equity_quote":str(equity),"assumed_maintenance_quote":str(maintenance),"status":"SYNTHETIC_RISK_NUMERIC_ONLY"}
def funding(f,position):
 required={"schedule_known_at","funding_time","mark_event_time","mark_available_at","rate_available_at","processing_time","position_event_time","position_available_at","source_gap","funding_rate","mark_price","index_price","rate_type","quantity_base","rule_status"}
 need(type(f) is dict and set(f)==required,"HOLD_UNKNOWN_FUNDING_CONTRACT")
 need(f["source_gap"] is False,"HOLD_SOURCE_GAP")
 need(f["rule_status"]=="ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT" and f["rate_type"]=="Regular","HOLD_FUNDING_RULE")
 times=["schedule_known_at","funding_time","mark_event_time","mark_available_at","rate_available_at","processing_time","position_event_time","position_available_at"]
 need(all(type(f[k]) is int for k in times),"HOLD_UNKNOWN_FUNDING_CLOCK")
 t=f["funding_time"];proc=f["processing_time"]
 need(f["schedule_known_at"]<t and f["position_event_time"]<t and f["position_event_time"]<=f["position_available_at"]<t and f["position_event_time"]==position["position_event_time"] and f["position_available_at"]==position["position_available_at"],"HOLD_POSITION_PIT")
 need(f["mark_event_time"]==t and t<=f["mark_available_at"]<=proc and t<=f["rate_available_at"]<=proc and proc>=t,"HOLD_FUNDING_MARK_OR_RATE_PIT")
 need(f["quantity_base"]==position["quantity_base"],"HOLD_POSITION_IDENTITY")
 need(type(f["mark_price"]) is str,"HOLD_UNKNOWN_MARK")
 need(type(f["funding_rate"]) is str,"HOLD_UNKNOWN_FUNDING")
 m=q(f["mark_price"]);idx=q(f["index_price"]);r=q(f["funding_rate"]);signed=q(f["quantity_base"])
 need(m>0 and idx>0 and abs(r)<1,"HOLD_FUNDING_PRICE_RATE_DOMAIN")
 # Index only retained as separately typed observable, never used as mark.
 return -signed*m*r
def fixed_profile(sign,rs):
 need((sign,rs) in CASES,"FIXED_CASE")
 qty=sign*QTY;rate=rs*Q(1,1000)
 fee1=abs(qty)*ENTRY*FEE_RATE;fee2=abs(qty)*EXIT*FEE_RATE;reserved=abs(qty)*ENTRY*INITIAL_MARGIN
 fund=-qty*MARK*rate;settlement=qty*(EXIT-ENTRY)
 n=cents(fund);p=cents(settlement);assert n==-11*sign*rs and p==2000*sign
 # Literal cent expectations independent from original ledger.normalize/project_balances implementation.
 posts=((("origin","PAPER",-100000),("wallet","PAPER",100000)),
        (("wallet","PAPER",-10010),("storage","PAPER",10000),("fee-sink","PAPER",10)),
        (("origin","PAPER",-n),("wallet","PAPER",n)),
        (("storage","PAPER",-10000),("origin","PAPER",-p),("wallet","PAPER",10000+p-12),("fee-sink","PAPER",12)))
 # At settlement, credit/debit PnL, release margin and debit assumed closing fee as one existing atomic event.
 events=tuple(L.entry(f"L{j+1:02d}","opening" if j==0 else "allocation",lines([(a,d) for a,u,d in rows])) for j,rows in enumerate(posts))
 balances=({}, {("origin","PAPER"):-100000,("wallet","PAPER"):100000},
 {("origin","PAPER"):-100000,("wallet","PAPER"):89990,("storage","PAPER"):10000,("fee-sink","PAPER"):10},
 {("origin","PAPER"):-100000-n,("wallet","PAPER"):89990+n,("storage","PAPER"):10000,("fee-sink","PAPER"):10},
 {("origin","PAPER"):-100000-n-p,("wallet","PAPER"):99978+n+p,("fee-sink","PAPER"):22})
 labs=("opening","position","funding","settlement")
 labels={s:(i+1,events[i]) for i,s in enumerate(labs)}
 profile=L.FixedProfile(APP,SCOPE,events,labels,posts,balances,(None,)*4)
 pident=sha({"study":STUDY,"sign":sign,"rate_sign":rs,"product":PRODUCT})
 pos={"quantity_base":str(qty),"entry_price":str(ENTRY),"position_event_time":0,"position_available_at":1,"confirmed":"FIXED_ARTIFICIAL_POSITION_FACT_NO_FILL","fee_rate_assumed":str(FEE_RATE),"initial_margin_assumed":str(INITIAL_MARGIN)}
 f={"schedule_known_at":2,"funding_time":BOUNDARY,"mark_event_time":BOUNDARY,"mark_available_at":11,"rate_available_at":11,"processing_time":12,"position_event_time":0,"position_available_at":1,"source_gap":False,"funding_rate":str(rate),"mark_price":str(MARK),"index_price":str(INDEX),"rate_type":"Regular","quantity_base":str(qty),"rule_status":"ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT"}
 close={"quantity_base":str(qty),"confirmed":"FIXED_ARTIFICIAL_SETTLEMENT_FACT_NO_FILL","settlement_price":str(EXIT),"event_time":20,"available_at":21,"processing_time":22,"fee_rate_assumed":str(FEE_RATE),"rule_status":"ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT","source_gap":False}
 details=({"cash_quote":"1000"},pos,f,close)
 facts=tuple({"id":f"F{i+1:02d}","kind":lab,"profile_id":pident,"study":STUDY,"product":PRODUCT,"facts":details[i],"target_event":events[i]["id"],"target_sha256":sha(events[i])} for i,lab in enumerate(labs))
 rc=tuple({"scope":SCOPE,"event_id":x["id"],"status":"COMMITTED_FIXED_SYNTHETIC_SOURCE_EFFECT","study":STUDY,"target_event":x["target_event"],"external_dispatches":0,"real_orders":0,"real_funds":False} for x in facts)
 return profile,facts,rc,n,p
def guard_path(path):
 p=Path(path)
 need(p.parent.resolve()==(ROOT/"actual").resolve() and p.name in {"long-pos.sqlite","long-neg.sqlite","short-pos.sqlite","short-neg.sqlite"},"NEW_FIXED_ISOLATED_DB_ONLY")
 return p
def audit(db,profile,facts,rc):
 er,b=L._audit(db,profile)
 prior=db.execute("SELECT seq,source_id,payload,payload_sha256,receipt FROM source_facts ORDER BY seq").fetchall()
 n=audit_prefix(prior,[event_row(i,f,r,APP) for i,(f,r) in enumerate(zip(facts,rc),1)])
 need(len(er)==n,"SOURCE_EFFECT_COUNT")
 links=db.execute("SELECT s.source_id,s.linked_event,e.payload_sha256 FROM source_facts s JOIN events e ON e.event_id=s.linked_event ORDER BY s.seq").fetchall()
 need(links==[(f["id"],f["target_event"],f["target_sha256"]) for f in facts[:n]],"SOURCE_EFFECT_LINK")
 return prior,b
def consume(path,sign,rs,label,actual=None):
 p=guard_path(path);profile,facts,rc,n,pnl=fixed_profile(sign,rs);i=("opening","position","funding","settlement").index(label);fixed=facts[i];r=rc[i]
 f=fixed if actual is None else actual
 with transaction(p,APP,"rw") as db:
  prior,b=audit(db,profile,facts,rc)
  need(type(f) is dict and set(f)==set(fixed) and f["profile_id"]==fixed["profile_id"] and f["study"]==STUDY and f["product"]==PRODUCT and f["id"]==fixed["id"] and f["kind"]==label,"HOLD_SOURCE_IDENTITY")
  old=next((x for x in prior if x[1]==f["id"]),None)
  if event_disposition(old,i+1,len(prior),f,r,APP)=="REPLAY_NO_NEW_EFFECT":return "REPLAY_NO_NEW_EFFECT",None
  d=f["facts"];wallet=Q(b["wallet","PAPER"],100);reserve=Q(b["storage","PAPER"],100)
  pos=facts[1]["facts"];qty=q(pos["quantity_base"]);entry=q(pos["entry_price"]);risk=None
  if label=="opening":need(d=={"cash_quote":"1000"},"FIXED_OPENING")
  elif label=="position":
   need(type(d) is dict and d.get("confirmed")=="FIXED_ARTIFICIAL_POSITION_FACT_NO_FILL","HOLD_POSITION_FACT")
   need(d.get("fee_rate_assumed") is not None and d.get("initial_margin_assumed") is not None,"HOLD_UNKNOWN_FEE_OR_MARGIN")
   reserve_amt,fee=reserve_rule(wallet,q(d["quantity_base"]),q(d["entry_price"]),q(d["fee_rate_assumed"]),q(d["initial_margin_assumed"]))
   need(cents(reserve_amt)==10000 and cents(fee)==10,"HOLD_POSITION_ECONOMIC_PROFILE")
  elif label=="funding":
   fund=funding(d,pos)
   need(cents(fund)==n,"HOLD_FUNDING_ECONOMIC_PROFILE")
   risk=risk_mark(wallet+fund,reserve,qty,entry,q(d["mark_price"]),MAINT_MARGIN)
   need(wallet+fund>=0,"HOLD_FUNDING_CASH_CAPACITY")
  else:
   need(type(d) is dict and d.get("source_gap") is False,"HOLD_SOURCE_GAP")
   need(d.get("confirmed")=="FIXED_ARTIFICIAL_SETTLEMENT_FACT_NO_FILL" and d.get("rule_status")=="ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT" and d.get("fee_rate_assumed") is not None,"HOLD_SETTLEMENT_RULE")
   need(all(type(d.get(k)) is int for k in ("event_time","available_at","processing_time")) and d["event_time"]>BOUNDARY and d["event_time"]<=d["available_at"]<=d["processing_time"],"HOLD_SETTLEMENT_PIT")
   need(d["quantity_base"]==pos["quantity_base"] and cents(qty*(q(d["settlement_price"])-entry))==pnl and cents(abs(qty)*q(d["settlement_price"])*q(d["fee_rate_assumed"]))==12,"HOLD_SETTLEMENT_ECONOMIC_PROFILE")
   need(wallet+reserve+Q(pnl,100)-Q(12,100)>=0,"HOLD_SETTLEMENT_CASH")
  need(f==fixed,"HOLD_FIXED_FACT_REQUIRED")
  _,event=profile.labels[label]
  need(f["target_event"]==event["id"] and f["target_sha256"]==sha(event),"HOLD_SOURCE_EFFECT_IDENTITY")
  need(L._apply_in_transaction(db,label,profile=profile)=="ARTIFICIAL_LEDGER_APPENDED","DUPLICATE_EFFECT")
  db.execute("INSERT INTO source_facts VALUES(?,?,?,?,?,?)",(*event_row(i+1,f,r,APP),event["id"]))
  audit(db,profile,facts,rc)
 return "COMMITTED",risk
def reconcile(path,sign,rs):
 p=guard_path(path);profile,facts,rc,n,pnl=fixed_profile(sign,rs)
 with transaction(p,APP) as db:
  prior,b=audit(db,profile,facts,rc)
  return {"facts":len(prior),"ledger_events":db.execute("select count(*) from events").fetchone()[0],"postings":db.execute("select count(*) from postings").fetchone()[0],"cash_quote_cents":b["wallet","PAPER"],"reserved_quote_cents":b["storage","PAPER"],"fees_quote_cents":b["fee-sink","PAPER"],"balanced_by_unit":{u:sum(v for (a,k),v in b.items() if k==u) for u in L.SCALES}}
def main():
 os.umask(0o077);out=ROOT/"actual";out.mkdir(mode=0o700,exist_ok=False)
 pins=json.loads((ROOT/"source-pins.json").read_bytes())
 for name,x in pins["exact_files"].items():need(hashlib.sha256((ROOT/"df_fr_c"/name).read_bytes()).hexdigest()==x["sha256"],"C5_EXACT_SOURCE_PIN")
 checks=0;negative=[];results={}
 def ck(x):
  nonlocal checks;need(x,"CONTROL");checks+=1
 for sign,rs in CASES:
  name=("long" if sign>0 else "short")+"-"+("pos" if rs>0 else "neg");p=out/(name+".sqlite")
  L._init_storage(p,APP);profile,facts,rc,n,pnl=fixed_profile(sign,rs)
  ck(consume(p,sign,rs,"opening")[0]=="COMMITTED")
  def refuse(label,modifier,expected):
   nonlocal checks
   before=reconcile(p,sign,rs);bad=copy.deepcopy(facts[("opening","position","funding","settlement").index(label)]);modifier(bad)
   try:consume(p,sign,rs,label,bad)
   except ContractError as e:
    ck(str(e)==expected);ck(reconcile(p,sign,rs)==before);negative.append({"case":name,"reason":str(e),"no_effect":True})
   else:raise ContractError("NEGATIVE_CONTROL_WRONGLY_ACCEPTED")
  if (sign,rs)==(1,1):
   refuse("position",lambda z:z["facts"].update(quantity_base="2"),"REFUSED_SYNTHETIC_MARGIN_CAPACITY")
   refuse("position",lambda z:z["facts"].update(fee_rate_assumed=None),"HOLD_UNKNOWN_FEE_OR_MARGIN")
  ck(consume(p,sign,rs,"position")[0]=="COMMITTED")
  before=reconcile(p,sign,rs);ck(before["cash_quote_cents"]==89990 and before["reserved_quote_cents"]==10000 and before["fees_quote_cents"]==10)
  if (sign,rs)==(1,1):
   refuse("funding",lambda z:z["facts"].update(mark_price=None),"HOLD_UNKNOWN_MARK")
   refuse("funding",lambda z:z["facts"].update(funding_rate=None),"HOLD_UNKNOWN_FUNDING")
   refuse("funding",lambda z:z["facts"].update(rate_available_at=13),"HOLD_FUNDING_MARK_OR_RATE_PIT")
   refuse("funding",lambda z:z["facts"].update(mark_event_time=9),"HOLD_FUNDING_MARK_OR_RATE_PIT")
   refuse("funding",lambda z:z["facts"].update(source_gap=True),"HOLD_SOURCE_GAP")
   refuse("funding",lambda z:z["facts"].update(rate_type="Special"),"HOLD_FUNDING_RULE")
   refuse("funding",lambda z:z["facts"].update(position_event_time=10),"HOLD_POSITION_PIT")
  state,risk=consume(p,sign,rs,"funding");ck(state=="COMMITTED")
  after=reconcile(p,sign,rs);ck(after["cash_quote_cents"]==89990+n and after["reserved_quote_cents"]==10000 and after["fees_quote_cents"]==10)
  ck(consume(p,sign,rs,"funding")[0]=="REPLAY_NO_NEW_EFFECT" and reconcile(p,sign,rs)==after)
  if (sign,rs)==(1,1):
   refuse("funding",lambda z:z["facts"].update(mark_price="900"),"MOCK_EVENT_ID_CONFLICT")
   refuse("settlement",lambda z:z["facts"].update(source_gap=True),"HOLD_SOURCE_GAP")
  ck(consume(p,sign,rs,"settlement")[0]=="COMMITTED")
  final=reconcile(p,sign,rs)
  ck(final["facts"]==final["ledger_events"]==4 and final["postings"]==11 and final["cash_quote_cents"]==99978+n+pnl and final["reserved_quote_cents"]==0 and final["fees_quote_cents"]==22 and set(final["balanced_by_unit"].values())=={0})
  ck(consume(p,sign,rs,"settlement")[0]=="REPLAY_NO_NEW_EFFECT" and reconcile(p,sign,rs)==final)
  results[name]={"funding_quote_cents":n,"incorrect_index_based_funding_quote_cents":-9*sign*rs,"realized_pnl_quote_cents":pnl,"position_mark_risk":risk,"before_funding":before,"after_funding":after,"final":final}
 # One synthetic arithmetic risk probe on exact mark, no liquidation or post; C5 existing unknown-effect contract remains separate.
 try:risk_mark(Q(89990,100),Q(100),-QTY,ENTRY,Q(20000),MAINT_MARGIN)
 except ContractError as e:
  ck(str(e)=="HOLD_SYNTHETIC_MARGIN_RISK_NO_LIQUIDATION");negative.append({"case":"synthetic_adverse_mark_risk_only","reason":str(e),"no_effect":True})
 else:raise ContractError("RISK_PROBE_WRONGLY_ACCEPTED")
 report={"status":"PASS_FIXED_SYNTHETIC_USDM_SOURCE_BOUND_C5_LEDGER_ONLY","checks":checks,"cases":results,"negative_controls":negative,"actual_ledger_kernel_sha256":pins["exact_files"]["ledger_mock.py"]["sha256"],"actual_transaction_contract_sha256":pins["exact_files"]["mock_contract.py"]["sha256"],"source_scope":"SYNTHETIC_INPUTS_ONLY","fees_and_margin":"EXPLICIT_ASSUMPTIONS_ONLY_NO_VENUE_FACT","funding_clock":"schedule known before boundary; realized rate and associated mark available later; post at processing time, never pre-event strategy information","formal_qualification":"NOT_EVALUATED","independent_financial_evidence":"NOT_ESTABLISHED","real_orders":0,"virtual_exchange_fills":0,"market_requests":0,"frozen_reads":0}
 (ROOT/"synthetic-economic-result.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
 print(json.dumps({"status":report["status"],"checks":checks,"case_count":len(results),"negative_controls":len(negative),"source_facts":sum(v["final"]["facts"] for v in results.values()),"ledger_events":sum(v["final"]["ledger_events"] for v in results.values()),"postings":sum(v["final"]["postings"] for v in results.values()),"real_orders":0,"virtual_exchange_fills":0,"market_requests":0,"frozen_reads":0},sort_keys=True))
if __name__=="__main__":main()

