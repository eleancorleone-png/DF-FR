"""Exact marked PnL attribution of one native net account to complementary research sleeve labels.
Internal ownership relabels are not fills, market trades, cash withdrawals or independent accounts.
"""
import json,hashlib,sqlite3,collections
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
raw=(P/"native-week-netting-first-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="dd7675b2c6163c8303cfc3b9b90602eb075a75507b051a410a30fda405c6f475"
data=json.loads(raw);assert len(data["rows"])==12 and not data["errors"]
source=(P/"native-week-strategy-inputs-private.json").read_bytes();assert hashlib.sha256(source).hexdigest()=="9bc95d2e082df40dcfd9f26d31ae32132a78063dc1bf029b06cc8cbf45b80f7d"
book={r["decision_ns"]:r for r in json.loads(source)["books"]}
db=sqlite3.connect(P/"native-week-net-attribution-private.sqlite");db.execute("create table if not exists record(case_id text,seq integer,kind text,payload text,primary key(case_id,seq))")
new=dup=checked=transfers=simfills=fundingposts=0;out=[]
for idx in range(0,12,3):
 a,b,net=data["rows"][idx:idx+3];assert [a["policy"],b["policy"],net["policy"]]==["trend","reversion","union"]
 cap=F(net["cap"]);case=net["cap"];assert F(a["cap"])+F(b["cap"])==cap;ds={r["time_ns"]:r for r in net["decisions"]};rs={r["time_ns"]:r for r in net["rates"]}
 sleeves={"trend":F(0),"reversion":F(0)};owner=None;pos=F(0);lastmark=None;seq=0;fee=F(0);funding=F(0);private_transfers=0
 targets={x["time_ns"]:(F(x["target_qty"]),F(y["target_qty"])) for x,y in zip(a["decisions"],b["decisions"])}
 fills=collections.defaultdict(list)
 for f in net["fills"]:fills[f["label"]].append(f)
 def rec(kind,extra):
  global new,dup,checked,seq
  record=json.dumps(dict(extra,owner=owner,position=str(pos),trend_contribution=str(sleeves["trend"]),reversion_contribution=str(sleeves["reversion"])),sort_keys=True,separators=(",",":"))
  old=db.execute("select kind,payload growth from record where case_id=? and seq=?",(case,seq)).fetchone()
  if old is None:db.execute("insert into record values(?,?,?,?)",(case,seq,kind,record));new+=1
  elif old==(kind,record):dup+=1
  else:raise ValueError("IMMUTABLE_ATTRIBUTION_CONFLICT")
  seq+=1;checked+=1
 with db:
  rec("OPEN_ACCOUNT",{"cap":str(cap)})
  for t in sorted(set(ds)|set(rs)):
   if t in rs:
    r=rs[t];flow=F(r["flow"]);assert F(r["qty"])==pos
    if pos:
     assert owner is not None;sleeves[owner]+=flow
    else:assert flow==0
    funding+=flow;fundingposts+=1;rec("FUNDING_ATTRIBUTION",dict(time_ns=t,flow=str(flow)))
    continue
   r=ds[t];mark=F(book[t]["ref"]["mark"])
   assert F(r["position_before"])==pos
   if pos:
    assert owner is not None and lastmark is not None;sleeves[owner]+=pos*(mark-lastmark)
   lastmark=mark;assert abs(cap+sum(sleeves.values())-F(r["marked_equity"]))<F(".000001")
   rec("MARK_TO_MARKET_ATTRIBUTION",dict(time_ns=t))
   ta,tb=targets[t];assert ta+tb==F(r["target_qty"]) and not(ta and tb)
   next_owner="trend" if ta else "reversion" if tb else None
   if pos and next_owner and owner!=next_owner:
    assert not fills[str(t)] # in these fixed complementary paths, ownership relabel has no native execution
    owner=next_owner;private_transfers+=1;transfers+=1;rec("ATTRIBUTION_RELABEL_NO_ORDER",dict(time_ns=t))
   elif next_owner:owner=next_owner
   for f in fills[str(t)]:
    q,p,fc=F(f["qty"]),F(f["price"]),F(f["fee"]);sign=1 if f["side"]=="buy" else -1
    assert owner is not None;sleeves[owner]+=sign*q*(mark-p)-fc;pos+=sign*q;assert pos>=0
    fee+=fc;simfills+=1;rec("NATIVE_FILL_ATTRIBUTION",dict(time_ns=t,side=f["side"],qty=str(q),price=str(p),fee=str(fc)))
   if not pos:owner=None
  assert pos==F(net["ending_position"])
  terminal=cap+sum(sleeves.values());assert abs(terminal-F(net["ending_sample_equity"]))<F(".000001")
  rec("TERMINAL_ATTRIBUTION",dict(capital=str(cap),terminal=str(terminal)))
 out.append(dict(case=case,transfers=private_transfers,terminal_negative=terminal<cap,contribution_sum_matches=True,one_native_wallet=True))
assert len(out)==4 and db.execute("select count(*) from record").fetchone()==(checked,);db.close()
print(json.dumps(dict(status="L1_NETTED_NATIVE_ACCOUNT_ATTRIBUTION_RECONCILED",scenarios=len(out),attribution_records=checked,recorded_new=new,duplicates=dup,ownership_relabels_without_native_orders=transfers,native_fill_attributions=simfills,funding_attributions=fundingposts,terminal_matches=sum(x["contribution_sum_matches"] for x in out),net_account_negative=sum(x["terminal_negative"] for x in out),real_orders=0,raw_rows_public=0,scope="Two research labels share one native virtual account; mark-to-market increments attributed to prior owner, actual fee and funding flows exactly once, ownership relabel not a fill or separate cash. Matching native terminal observed equity, not independent sleeve NAV or actual market profit."),sort_keys=True,indent=2))
