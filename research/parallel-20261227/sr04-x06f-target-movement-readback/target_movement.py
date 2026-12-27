"""Readback-only X06F/SR04 normalized target movement diagnostic; no generator or engine."""
import hashlib,base64,gzip,json,itertools,sys
from fractions import Fraction as Q
from pathlib import Path
PINS={
 "prepared":(31156,"58baeb7b76557427d3ebefbc056d765f477ba1f0a0b95f8412600e44789723e2",23366,"43b33ba00ebd4e704a2f50e6abc95f2ac01cfdcd93fa27a82eb26aca83ee65d0",235664,"50c7e4d9123531fd912a6367ebd9a96613107ea5a0e7907f877271125659b983"),
 "native":(43464,"2867905a6bbba701c88f595608d6d67b0a27f67575db27e2c604d5a7d30500ba",32598,"f75c56db06d715f2b84e4fabb7a02014629746885a4629d99cdb6efe03bf21ea",550357,"b25a350164d9f45df24c4d8df9eadc9e81b08eb4ef52b74c6cef1258bc5ed3a5")}
ARMS=("MEMORYLESS","LATCH","EXPIRING")
WORLDS=("ALIGNED","PERSISTENT_MISMATCH","NULL_MARKER")
SEED=202612279000
START=1735862400000
REASONS=("WARMUP","HOLD_POSITION","FLAT","ZERO_SIZE","MIN_NOTIONAL","CASH_BUDGET","INVENTORY","OK")
class Hold(ValueError):pass
def need(v,r):
 if not v:raise Hold(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return sha(canon(x))
def read(k,raw):
 n,h,gn,gh,rn,rh=PINS[k]
 need(len(raw)==n and sha(raw)==h,k+"_PART_PIN")
 g=base64.b64decode(raw,validate=True);need(len(g)==gn and sha(g)==gh,k+"_GZIP_PIN")
 b=gzip.decompress(g);need(len(b)==rn and sha(b)==rh,k+"_RAW_PIN")
 return json.loads(b)
def half(n):return str(Q(n,2))
def run(prepared_part,native_part):
 p=read("prepared",prepared_part);n=read("native",native_part)
 need(p["status"]=="PREPARED_EXPLORATORY_NOT_NATIVE" and n["status"]=="PASS_SCOPED_NATIVE_MATCHED" and n["prepared_sha256"]==PINS["prepared"][-1] and n["verified_fields"]==15120,"ARCHIVE_STATUS")
 need(p["selected"]["LATCH"]==p["selected"]["EXPIRING"] and p["selected"]["MEMORYLESS"]!=p["selected"]["LATCH"] and set(p["selected"])==set(ARMS) and all(len(x)==2 for x in p["selected"].values()),"SELECTION")
 nc={a["case_id"]:a for a in n["native_cases"]}
 need(len(nc)==len(n["native_cases"])==len(p["native_cases"])==9,"CASE_COUNT")
 all_cases={};summary={};verified=0
 for q in p["native_cases"]:
  c=q["case"];w=c["scene"];rows=q["rows"];sig=c["signals"];f=q["fast_ledger"];arm_list=q["arms"];k=c["case_id"]
  need(w in WORLDS and len(arm_list)==1 and arm_list[0] in ARMS,"CASE_SCOPE")
  arm=arm_list[0];need((w,arm) not in all_cases and k in nc,"CASE_UNIQUE")
  need(len(rows)==len(f)==len(sig)==120 and sig[:5]==[None]*5 and all(type(x) is bool for x in sig[5:]),"CASE_SHAPE")
  need(digest(rows)==c["rows_sha"] and digest(sig)==c["signal_sha"] and digest(f)==q["fast_ledger_sha256"] and c["candidate"]==digest([arm,p["selected"][arm]]) and k==digest({i:c[i] for i in ("scene","candidate","rows_sha","signal_sha")}),"CASE_PIN")
  prior=[x for x in p["tests"][arm][w] if x["seed"]==SEED]
  need(len(prior)==1 and prior[0]["intent_sha"]==c["signal_sha"] and prior[0]["ledger_sha"]==q["fast_ledger_sha256"],"SEED0_BINDING")
  a=nc.pop(k);act=a["actual"];actual=act["rows"];o=act["oracle"]
  need(a["arms"]==arm_list and a["passed"] and a["mismatched_rows"]==[] and act["status"]=="PASS_SCOPED" and act["scene"]==w and act["candidate"]==c["candidate"] and act["signal_sha"]==c["signal_sha"] and act["rows_sha"]==c["rows_sha"] and act["case_id"]==k and act["case_hash"]==k and (act["capital"],act["depth"],act["rule"])==(100000,2,"proportional"),"NATIVE_BIND")
  ts=[r[2] for r in rows];need(ts==[START+60000*(i+1) for i in range(120)] and len(actual["rows"])==len(o)==120 and actual["reveals"]==[[t,s] for t,s in zip(ts,sig)] and not actual["errors"] and actual["open_orders"]==0,"TIMING")
  orders={r["t"]:r for r in actual["orders"]};need(len(orders)==len(actual["orders"]),"ORDER_TIME")
  fills={r["id"]:r for r in actual["fills"]};need(len(fills)==len(actual["fills"]),"FILL_ID")
  events=[];used_fills=set();used_orders=set();used_cancel=set();trace=[]
  for i,(t,s,fast,r,z) in enumerate(zip(ts,sig,f,o,actual["rows"])):
   sign="WARMUP" if s is None else ("LONG" if s else "FLAT")
   y=[{"WARMUP":-1,"FLAT":0,"LONG":1}[r["signal"]],REASONS.index(r["reason"]),{"NONE":0,"BUY":1,"SELL":-1}[r["action"]],r["cash_before8"],r["base_before_lot"],r["requested_lot"],r["filled_lot"],r["price_cents"],r["fee8"],r["remaining_lot"],r.get("consumed_before_lot",0),r.get("available_lot",0),r["cash_after8"],r["base_after_lot"]]
   need(y==fast and r["t"]==z["t"]==t and r["signal"]==z["signal"]==sign and r["action"]==z["action"] and r["reason"]==z["reason"] and Q(z["cash_before"])*10**8==r["cash_before8"] and Q(z["base_before"])*1000==r["base_before_lot"] and Q(z["requested"])*1000==r["requested_lot"],"ROW_BIND")
   ns=(t+1)*1000000;events.extend([["BAR",t*1000000],["SNAPSHOT",ns]])
   side=y[2];req,fill,rem=y[5],y[6],y[9]
   need(req>=0 and fill>=0 and rem==req-fill and y[13]==y[4]+side*fill and min(y[3],y[4],y[12],y[13])>=0,"QUANTITY_CONSERVATION")
   if i:need(y[3]==f[i-1][12] and y[4]==f[i-1][13],"CARRY")
   else:need(y[3]==10**13 and y[4]==0,"ORIGIN")
   if i<5:need(side==req==fill==rem==y[4]==y[13]==0,"WARMUP")
   if side:
    zorder=orders[t];oid=zorder["id"];need(oid not in used_orders and Q(zorder["requested"])*1000==req and Q(zorder["filled"])*1000==fill and Q(zorder["leaves"])*1000==rem and zorder["side"]==r["action"] and Q(zorder["limit_price"])*100==y[7],"ORDER_BIND")
    used_orders.add(oid);events.append(["SUBMIT",ns])
    if fill:
     zfill=fills[oid];commission,ccy=zfill["commission"].split()
     need(oid not in used_fills and zfill["ns"]==ns and zfill["side"]==r["action"] and Q(zfill["qty"])*1000==fill and Q(zfill["price"])*100==y[7] and ccy=="USDT" and Q(commission)*10**8==y[8],"FILL_BIND")
     used_fills.add(oid);events.append(["FILL",ns])
    else:need(oid not in fills and y[8]==0,"ZERO_FILL")
    if rem:
     need(zorder["status"]=="CANCELED","CANCEL_STATUS");used_cancel.add(oid);events.append(["CANCEL",ns])
    else:need(zorder["status"]=="FILLED" and fill>0,"FILL_STATUS")
   else:need(t not in orders and req==fill==rem==0,"NONE_ORDER")
   verified+=14
   trace.append({"t":t,"intent":s,"held_before_lot":y[4],"held_after_lot":y[13],"order_side":side,"requested_lot":req,"filled_lot":fill,"remaining_lot":rem,"cash_after8":y[12]})
  need(used_orders=={x["id"] for x in actual["orders"]} and used_fills==set(fills) and used_cancel==set(actual["cancels"]) and events==actual["events"] and Q(actual["cash"])*10**8==f[-1][12] and Q(actual["base"])*1000==f[-1][13],"EVENT_BIND")
  all_cases[w,arm]=(rows,c["rows_sha"],sig)
  summary[w+"/"+arm]={"case_id":k,"rows_sha":c["rows_sha"],"signal_sha":c["signal_sha"],"scope":"independent original ledger only; no cross-sleeve arithmetic on fills","intent_final":sig[-1],"actual_terminal_held_lot":f[-1][13],"actual_terminal_cash8":f[-1][12],"actual_orders":len(orders),"actual_fills":len(fills),"actual_request_lot_sum":sum(x["requested_lot"] for x in trace),"actual_fill_lot_sum":sum(x["filled_lot"] for x in trace),"actual_remaining_lot_sum":sum(x["remaining_lot"] for x in trace),"trace_columns":["t","intent","held_before_lot","held_after_lot","order_side","requested_lot","filled_lot","remaining_lot","cash_after8"],"trace":[list(x.values()) for x in trace]}
 need(not nc and set(all_cases)==set(itertools.product(WORLDS,ARMS)) and verified==15120,"COVERAGE")
 pairs=[]
 for w in WORLDS:
  for left,right in itertools.combinations(ARMS,2):
   ra,ha,sa=all_cases[w,left];rb,hb,sb=all_cases[w,right];need(ha==hb and ra==rb,"SAME_PATH")
   prev=(0,0);counts={};gs=ns=rs=0;deltas=[]
   for i,(a,b) in enumerate(zip(sa[5:],sb[5:]),5):
    cur=(int(a),int(b));da,db=(cur[0]-prev[0],cur[1]-prev[1]);g=abs(da)+abs(db);net=abs(da+db);red=g-net
    need(red==2*min(sum(max(v,0) for v in (da,db)),sum(max(-v,0) for v in (da,db))),"TRIANGLE")
    counts[str(da)+","+str(db)]=counts.get(str(da)+","+str(db),0)+1
    gs+=g;ns+=net;rs+=red;prev=cur;deltas.append([ra[i][2],da,db,g,net,red])
   # Alternative aggregate via disjoint signed transition categories, not reused per-row G,N,R.
   plus=counts.get("1,1",0);minus=counts.get("-1,-1",0);opp=counts.get("1,-1",0)+counts.get("-1,1",0)
   solo=sum(counts.get(k,0) for k in ("1,0","-1,0","0,1","0,-1"))
   need(sum(counts.values())==115 and gs==2*(plus+minus+opp)+solo and ns==2*(plus+minus)+solo and rs==2*opp and gs==ns+rs,"TABLE_ORACLE")
   need(sum(x[1] for x in deltas)==int(sa[-1]) and sum(x[2] for x in deltas)==int(sb[-1]),"TELESCOPE")
   if (left,right)==("LATCH","EXPIRING"):need(rs==0 and all(not b or a for a,b in zip(sa[5:],sb[5:])),"STRUCTURE_ZERO")
   pairs.append({"world":w,"pair":[left,right],"half_unit_scale":"1 stored delta integer = 1/2 abstract unit, not actual lot","valid_bars":115,"gross_target_movement":half(gs),"net_target_movement":half(ns),"cancellation_opportunity":half(rs),"opposite_movement_count":opp,"target_inventory_end":half(sum(prev)),"transition_counts":counts,"delta_trace_half_units":deltas})
 return {"status":"PASS_SCOPED_ARCHIVE_TARGET_MOVEMENT_DIAGNOSTIC","input_raw_sha256":{k:v[-1] for k,v in PINS.items()},"seed":SEED,"native_fields_bound":verified,"independent_ledger_summary":summary,"pair_world_matrix":pairs,"scope":"retrospective artificial normalized target geometry only; no shared-account fills, fees, net returns or strategy efficacy; 3 worlds and pair arms dependent","real_orders":0,"new_engine_runs":0,"new_gp_runs":0,"new_market_get":0}
if __name__=="__main__":
 try:
  need(len(sys.argv)==3,"EXACT_TWO_PUBLIC_PARTS")
  print(canon(run(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes())).decode())
 except Exception as e:
  print(canon({"status":"HOLD","reason":str(e) if isinstance(e,Hold) else type(e).__name__}).decode());raise SystemExit(2)
