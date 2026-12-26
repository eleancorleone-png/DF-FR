"""Bounded actual historical public event linkage. No reconstruction of unseen book."""
import json,collections,hashlib,statistics
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
def get(k):
 b=(P/f"kraken-m2-{k}-private.json").read_bytes();j=json.loads(b,parse_float=D);assert j["len"]==len(j["elements"]);return j["elements"],hashlib.sha256(b).hexdigest()
orders,oh=get("orders");fills,fh=get("executions");price,ph=get("price")
assert len(orders)==1000 and len(fills)==30 and len(price)==10
start=1797681600000;end=start+10000
for rows in (orders,fills,price):
 assert all(start<=x["timestamp"]<end for x in rows)
 assert len({(x["uid"],x["timestamp"],str(x["event"])) for x in rows})==len(rows)
 assert [x["timestamp"] for x in rows]==sorted(x["timestamp"] for x in rows)
last=orders[-1]["timestamp"]
# Strictly earlier than truncated boundary to avoid uncertain same-ms event ordering.
scope=[x for x in fills if x["timestamp"]<last]
placed={};seen_ids=set();types=collections.Counter();known_update_or_cancel=0;unknown=0;same_edit_uid=0
for x in orders:
 typ=next(iter(x["event"]));z=x["event"][typ];types[typ]+=1
 if typ=="OrderPlaced":
  o=z["order"];assert o["tradeable"].upper()=="PF_XBTUSD";placed[o["uid"]]=x["timestamp"];seen_ids.add(o["uid"])
 elif typ=="OrderUpdated":
  a,b=z["oldOrder"],z["newOrder"];same_edit_uid+=a["uid"]==b["uid"]
  if a["uid"] in placed and placed[a["uid"]]<=x["timestamp"]:known_update_or_cancel+=1
  else:unknown+=1
  seen_ids.update((a["uid"],b["uid"]))
 elif typ=="OrderCancelled":
  o=z["order"]
  if o["uid"] in placed and placed[o["uid"]]<=x["timestamp"]:known_update_or_cancel+=1
  else:unknown+=1
  seen_ids.add(o["uid"])
maker_placed=taker_placed=opposite=notional_ok=maker_limit_equal=0;differences=[];common_checks=0
for x in fills:
 y=x["event"]["Execution"]["execution"];a=y["makerOrder"];b=y["takerOrder"];q=D(y["quantity"]);p=D(y["price"])
 assert a["tradeable"].upper()==b["tradeable"].upper()=="PF_XBTUSD" and q>0 and p>0
 opposite+=a["direction"]!=b["direction"]
 v=D(y["usdValue"]);differences.append(abs(v-q*p))
 notional_ok+=abs(v-q*p)<=D(".01")
 if a.get("limitPrice") is not None:maker_limit_equal+=D(a["limitPrice"])==p
 if x["timestamp"]<last:
  maker_placed+=a["uid"] in placed and placed[a["uid"]]<=x["timestamp"]
  taker_placed+=b["uid"] in placed and placed[b["uid"]]<=x["timestamp"]
  common_checks+=1
marks=[(x["timestamp"],D(x["event"]["MarkPriceChanged"]["price"])) for x in price]
assert all(p>0 for _,p in marks)
errs=[]
for x in fills:
 y=x["event"]["Execution"]["execution"];lastknown=[v for t,v in marks if t<=x["timestamp"]]
 if lastknown:errs.append(abs(D(y["markPrice"])/lastknown[-1]-1)*10000)
r={"status":"L1_ACTUAL_PUBLIC_HISTORICAL_ORDER_EXECUTION_LINKAGE","source_hashes":{"orders":oh,"executions":fh,"mark":ph},"mark_unique_uid_count":len({x["uid"] for x in price}),"mark_unique_composite_event_count":len({(x["uid"],x["timestamp"],str(x["event"])) for x in price}),"order_events_page_rows":len(orders),"truncated_order_page":True,"strict_common_prefix_duration_ms":last-start,"order_event_types":dict(types),"observed_prior_placement_updates_or_cancels":known_update_or_cancel,"updates_or_cancels_without_observed_prior_placement":unknown,"same_edit_uid_rows":same_edit_uid,"actual_execution_rows_full_requested_interval":len(fills),"strict_prefix_execution_count":common_checks,"prefix_maker_prior_placement_links":maker_placed,"prefix_taker_prior_placement_links":taker_placed,"opposite_direction_execution_count":opposite,"actual_notional_price_quantity_check_within_cent":notional_ok,"max_abs_notional_diff":str(max(differences)),"maker_limit_price_equals_execution_count":maker_limit_equal,"prior_observed_mark_counts":len(errs),"mark_reported_vs_latest_public_prior_median_bp":float(statistics.median(errs)) if errs else None,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Official order page truncated, unknown prior orders and initial snapshot; strict common prefix only for linkage. Cannot reconstruct complete book, exact impact/latency or simulated fill truth. No raw IDs, prices or orders public."}
(P/"kraken-m2-event-audit-summary.json").write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True,indent=2))
