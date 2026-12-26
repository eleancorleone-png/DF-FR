"""Independent linear derivative wallet accounting over actual fixed virtual records."""
import json,sqlite3,hashlib,math,datetime as dt
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D
P=Path(__file__).resolve().parent
db=sqlite3.connect(f"file:{P/'kraken-week-ledger-private.sqlite'}?mode=ro",uri=True)
source=json.loads((P/"kraken-pf-xbt-funding-private.json").read_bytes(),parse_float=D)
rate={int(dt.datetime.fromisoformat(x["timestamp"].replace("Z","+00:00")).timestamp()*1000):F(x["fundingRate"]) for x in source["rates"]}
mark={x["time"]:x for x in json.loads((P/"kraken-pf-xbt-mark-week-private.json").read_bytes())["candles"]}
trade={x["time"]:x for x in json.loads((P/"kraken-pf-xbt-trade-week-private.json").read_bytes())["candles"]}
prior=json.loads((P/"kraken-funding-fee-summary.json").read_bytes())
rows=[];checks=0
for x in prior["results"]:
 cap=F(x["capital"]);case=x["capital"]+"-"+x["policy"];qty=F(0);entry=None
 wallet=cap;realized=fees=funding=F(0);peak=cap;dd=F(0);mins={F(".005"):cap,F(".01"):cap}
 ntrade=nfund=0
 for t in sorted(mark):
  ev={k:json.loads(v) for k,v in db.execute("select kind,payload from events where caseid=? and idx=?",(case,t))}
  if "TRADE_PROXY" in ev:
   q=ev["TRADE_PROXY"];delta=F(q["qty"]);price=F(q["price"]);fee=F(q["fee"])
   assert price==F(trade[t]["open"]) and fee==abs(delta)*price*F(".0005")
   if qty==0:
    assert delta>0;qty=delta;entry=price
   else:
    assert delta==-qty;rp=qty*(price-entry);realized+=rp;wallet+=rp;qty=F(0);entry=None
   wallet-=fee;fees+=fee;ntrade+=1;checks+=2
  q=ev["FUNDING_PERIOD"];assert F(q["qty"])==qty and F(q["rate"])==rate[t] and q["minutes"]==60
  v=-qty*rate[t];assert F(q["amount"])==v
  before=wallet;wallet+=v;funding+=v;nfund+=1;checks+=3
  m=F(mark[t]["close"]);lo=F(mark[t]["low"]);unrealized=qty*(m-entry) if qty else F(0)
  nav=wallet+unrealized
  assert nav==cap+realized+unrealized-fees+funding and nav>0;checks+=1
  for mm in mins:
   adverse=min(before,wallet)+(qty*(lo-entry) if qty else 0)-mm*qty*lo
   mins[mm]=min(mins[mm],adverse)
  peak=max(peak,nav);dd=max(dd,(peak-nav)/peak)
 assert qty==0 and entry is None and ntrade==x["virtual_trade_proxies"] and nfund==168
 assert math.isclose(float((wallet-cap)/cap),x["net_return"],abs_tol=1e-12)
 assert math.isclose(float(realized/cap),x["gross_return"],abs_tol=1e-12)
 assert math.isclose(float(fees/cap),x["fee_return"],abs_tol=1e-12)
 assert math.isclose(float(funding/cap),x["funding_return"],abs_tol=1e-12)
 assert math.isclose(float(dd),x["sampled_mark_drawdown"],abs_tol=1e-12)
 checks+=8
 rows.append({"capital":x["capital"],"policy":x["policy"],"realized_return":float(realized/cap),"fee_return":float(fees/cap),"funding_return":float(funding/cap),"net_return":float((wallet-cap)/cap),"conservative_adverse_mark_surplus_current_mm_proxy":float(mins[F(".005")]/cap),"conservative_adverse_mark_surplus_old_mm_stress":float(mins[F(".01")]/cap),"zero_terminal_position":True})
assert db.execute("select count(*) from events").fetchone()==(prior["actual_unique_ledger_events"],)
db.close()
j={"status":"L1_ACTUAL_INDEPENDENT_LINEAR_DERIVATIVE_WALLET_RECONCILIATION","actual_cases":len(rows),"independent_checks":checks,"rows":rows,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Independent contract wallet uses realized close PnL, entry-based unrealized mark PnL, exact official absolute funding and declared dated fee proxy; matches prior inventory-equivalent equity and ending net. Conservative hourly adverse mark considers smaller pre/post funding wallet; maintenance schedules hypothetical and no historical liquidation or execution claim."}
(P/"kraken-linear-wallet-audit.json").write_text(json.dumps(j,sort_keys=True,indent=2))
print(j["status"],len(rows),checks)
