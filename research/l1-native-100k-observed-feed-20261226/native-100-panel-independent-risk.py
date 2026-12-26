"""Independent exact read-only economic/position audit of committed native 100-job outputs.
Derived from native reported fills, not the matching engine or its strategy audit function.
No continuous risk, historical exact settlement or deployment qualification.
"""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json,collections
P=Path(__file__).resolve().parent;root=P/"native-100-job-panel-private"
plan=(P/"freeze-100-jobs.json").read_bytes();assert hashlib.sha256(plan).hexdigest()=="6a77278374bf4b6f11c088492609713f09906b8484d29b9c4e303167a52b406b";j=json.loads(plan)
src=(P/"native-week-strategy-inputs-private.json").read_bytes();assert hashlib.sha256(src).hexdigest()=="9bc95d2e082df40dcfd9f26d31ae32132a78063dc1bf029b06cc8cbf45b80f7d";s=json.loads(src);books={x["decision_ns"]:x for x in s["books"]};rates={x["time_ns"]:x for x in s["rates"]}
expected=[(p,c) for p in j["policy"] for c in j["virtual_initial_capital"]];assert len(expected)==100
out=[];missing=[];failed=[];checks=0;fills_count=0;funding_count=0;index=[]
for i,(policy,cap) in enumerate(expected):
 key=f"{i:03d}-{policy}-{cap}";p=root/(key+".json")
 if not p.exists():missing.append(key);continue
 raw=p.read_bytes();item=json.loads(raw);assert item["key"]==key and item["policy"]==policy and F(item["cap"])==cap
 index.append((key,hashlib.sha256(raw).hexdigest(),item["status"]))
 if item["status"]!="AUDITED":failed.append(key);continue
 r=item["result"];assert r["dense_book_count"]==120804
 cap=F(cap);wallet=cap;pos=avg=F(0);funding=fees=turn=realized=F(0);fs=collections.defaultdict(list);qs={x["time_ns"]:x for x in r["decisions"]};rs={x["time_ns"]:x for x in r["rates"]};orders={x["label"]:x for x in r["orders"]}
 for f in r["fills"]:fs[int(f["label"])].append(f)
 assert set(qs)==set(books) and set(rs)==set(rates) and not r["denied"] and not r["rejected"]
 peak=cap;dd=F(0);last_mark=None
 for t in sorted(set(qs)|set(rs)):
  if t in rs:
   actual=rs[t];reference=rates[t]["ref"]
   expected_f=-pos*F(rates[t]["rate"])*F(reference["index"]) if reference else F(0)
   assert reference is not None or pos==0
   assert F(actual["flow"])==expected_f and F(actual["qty"])==pos
   funding+=expected_f;funding_count+=1;checks+=1
   continue
  d=qs[t];book=books[t];mark=F(book["ref"]["mark"]);last_mark=mark
  eq=wallet+funding+pos*(mark-avg);assert F(d["position_before"])==pos and abs(eq-F(d["marked_equity"]))<=F(".000001")
  assert abs(wallet-F(d["native_wallet"]))<=F(".000001")
  peak=max(peak,eq);dd=max(dd,(peak-eq)/peak)
  side=d["side"];request=F(d["quantity"]);actual=fs[t];remaining=request
  if side:
   levels=book["asks" if side=="buy" else "bids"];oracle=[]
   for px,sz in levels:
    px,sz=F(px),F(sz);q=min(sz,remaining)
    if q:oracle.append((q,px));remaining-=q
    if not remaining:break
   assert [(F(z["qty"]),F(z["price"])) for z in actual]==oracle
   order=orders[str(t)];assert F(order["filled"])==request-remaining and F(order["leaves"])==remaining
   assert order["status"]==("CANCELED" if remaining else "FILLED")
  else:assert not actual and request==0
  for f in actual:
   q,p,fee=F(f["qty"]),F(f["price"]),F(f["fee"]);assert f["side"]==side and abs(fee-q*p*F(".00045"))<=F(".00000001")
   if side=="buy":avg=(pos*avg+q*p)/(pos+q);pos+=q
   else:
    assert q<=pos;profit=q*(p-avg);wallet+=profit;realized+=profit;pos-=q
    if not pos:avg=F(0)
   wallet-=fee;fees+=fee;turn+=q*p;fills_count+=1;checks+=1
  checks+=1
 assert last_mark is not None;terminal=wallet+funding+pos*(last_mark-avg)
 peak=max(peak,terminal);dd=max(dd,(peak-terminal)/peak)
 assert F(r["ending_position"])==pos and abs(F(r["ending_sample_equity"])-terminal)<=F(".000001") and abs(F(r["base_wallet"])-wallet)<=F(".000001") and abs(F(r["funding"])-funding)<=F(".000001")
 out.append(dict(policy=policy,capital=int(cap),net=(terminal-cap)/cap,gross_realized=realized/cap,fee=fees/cap,funding=funding/cap,turnover=turn/cap,dd=dd,remaining=pos!=0,orders=len(orders),fills=len(r["fills"]),partials=sum(z["status"]=="CANCELED" and F(z["filled"])>0 for z in orders.values()),zeros=sum(z["status"]=="CANCELED" and F(z["filled"])==0 for z in orders.values())))
summary=[]
for policy in j["policy"]:
 g=[x for x in out if x["policy"]==policy]
 if not g:continue
 def a(k):return float(sum(x[k] for x in g)/len(g))
 anchors=[dict(capital=x["capital"],terminal_return_proxy=float(x["net"]),observed_drawdown=float(x["dd"]),fee_to_cap=float(x["fee"]),funding_to_cap=float(x["funding"]),turnover_to_cap=float(x["turnover"]),partial_orders=x["partials"],zero_fill_orders=x["zeros"]) for x in g if x["capital"] in (1000,10000,100000,1000000)]
 summary.append(dict(policy=policy,cases=len(g),positive=sum(x["net"]>0 for x in g),negative=sum(x["net"]<0 for x in g),flat=sum(x["net"]==0 for x in g),mean_net_proxy=a("net"),net_proxy_range=[float(min(x["net"] for x in g)),float(max(x["net"] for x in g))],mean_observed_drawdown=a("dd"),mean_fee_cost=a("fee"),mean_funding_flow=a("funding"),mean_turnover=a("turnover"),orders=sum(x["orders"] for x in g),fills=sum(x["fills"] for x in g),partial_orders=sum(x["partials"] for x in g),zero_fill_orders=sum(x["zeros"] for x in g),remaining_positions=sum(x["remaining"] for x in g),capital_anchors=anchors))
print(json.dumps(dict(status="L1_INDEPENDENT_NATIVE_100_PANEL_ECONOMIC_AUDIT" if not missing and not failed else "PARTIAL_PANEL_AUDIT",planned=100,audited=len(out),missing_count=len(missing),failed_count=len(failed),independent_event_checks=checks,fill_checks=fills_count,funding_checks=funding_count,policy_results=summary,record_hash_index=hashlib.sha256(json.dumps(index,sort_keys=True,separators=(",",":")).encode()).hexdigest(),continuous_drawdown="UNKNOWN",qualified_strategies=0,raw_rows_public=0,real_orders=0,scope="Independent Fraction replay of final native fill outputs with fixed observed book, prior-index proxy funding, observed mark NAV. One source week and repeated capital variations, not independent statistical observations or full M7/L3 acceptance."),sort_keys=True,indent=2))
