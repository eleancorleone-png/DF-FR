import json,pathlib,hashlib,re,time,resource,sys,bisect
started=time.perf_counter_ns()
from decimal import Decimal as D
from importlib.metadata import version
from nautilus_trader.model import OrderBook,OrderBookDelta,OrderBookDeltas,BookOrder,BookType,BookAction,OrderSide,RecordFlag,InstrumentId,Price,Quantity
P=pathlib.Path(__file__).parent
def need(x,msg):
 if not x:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def cutoff_counts(times,cuts):
 need(bool(times) and all(type(x)is int for x in times),"TIME_TYPE")
 need(all(a<=b for a,b in zip(times,times[1:])),"OBSERVATION_ORDER")
 return [bisect.bisect_left(times,x) for x in cuts]
def controls():
 need(cutoff_counts([1,2,2,3],[2,3])==[1,3],"EXACT_TIE")
 need(cutoff_counts([1,2,3],[2])==cutoff_counts([1,2,99],[2]),"FUTURE_SUFFIX")
 try:cutoff_counts([2,1],[2])
 except ValueError as e:need(str(e)=="OBSERVATION_ORDER","UNSORTED_WRONG")
 else:raise ValueError("UNSORTED_ACCEPTED")
 return 3
def run():
 need(version("nautilus-trader")=="2.0.0rc11","RUNTIME")
 source=pathlib.Path(sys.argv[1])
 times=[];canonical=hashlib.sha256(b"[")
 with source.open("rb") as f:
  for line in f:
   need(line.endswith(b"\n"),"LINE_TERMINATION")
   raw=line[:-1]
   if times:canonical.update(b",")
   canonical.update(raw)
   times.append(json.loads(raw)["header"]["received_time"])
 canonical.update(b"]")
 need(canonical.hexdigest()=="49b0986f87650e3cac8e37a353565cc5094a7c396347a1809294bffd18b1f7e1","PREFIX_PIN")
 need(len(times)==4855,"GROUP_COUNT")
 def stream_groups():
  with source.open("rb") as f:
   for line in f:
    yield json.loads(line)
 minute=60_000_000_000
 cuts=[k*minute for k in range(times[0]//minute+1,times[-1]//minute+1)]
 counts=cutoff_counts(times,cuts)
 need(len(cuts)==2 and len(set(counts))==2,"TWO_BOUNDARIES")
 checks_by_count=dict(zip(counts,cuts))
 private_states=[];boundary_results=[]
 b=OrderBook(InstrumentId.from_str("SYNTHETIC_REPLAY_PROXY.BINANCE"),BookType.L2_MBP)
 ins=b.instrument_id
 oracle={"bid":{},"ask":{}};seq=None;checks=0;level_count=0;unknown_deletes=0;crossed=0;max_levels=0;noops=0;checkpoints=0
 for idx,ev in enumerate(stream_groups()):
  if idx>=max(counts):break
  h=ev["header"];levels=ev["levels"];snap=(idx==0);need(h["event_type"]==("snapshot" if snap else "update") and h["symbol"]=="BTCUSDT","EVENT_SCOPE")
  t=h["event_time"];obs=h["received_time"];need(type(t) is int and type(obs)is int and t>0 and obs>0,"TIME")
  ts=t*10**6
  if snap:
   u=h["last_update_id"];need(type(u)is int and u>=0,"SNAPSHOT_ID")
  else:
   U,u,pu=h["first_update_id"],h["final_update_id"],h["prev_final_update_id"]
   need(all(type(v)is int and v>=0 for v in (U,u,pu)) and U<=u and (pu==seq or (idx==1 and U<=seq<=u)),"CHAIN")
  seq=u;deltas=[]
  if snap:deltas.append(OrderBookDelta.clear(ins,seq,ts,obs));oracle={"bid":{},"ask":{}}
  identities=set()
  for i,(side,p,q) in enumerate(levels):
   need(side in {"bid","ask","noop"},"SIDE")
   need(type(p)is str and type(q)is str and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",p) is not None and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",q) is not None,"DECIMAL")
   a,z=D(p),D(q)
   if side=="noop":
    need(a==z==0 and len(levels)==1,"NOOP");noops+=1;continue
   need(a>0 and z>=0,"DECIMAL_RANGE")
   # Repeated level within a logical event is not silently normalized.
   need((side,a) not in identities,"DUPLICATE_LEVEL");identities.add((side,a))
   if snap:need(z>0,"SNAPSHOT_ZERO")
   if z==0:
    if a not in oracle[side]:unknown_deletes+=1
    oracle[side].pop(a,None)
   else:oracle[side][a]=z
   action=BookAction.ADD if snap else BookAction.DELETE if z==0 else BookAction.UPDATE
   order=BookOrder(OrderSide.BUY if side=="bid" else OrderSide.SELL,Price.from_str(p),Quantity.from_str(q),0)
   need(order.price.as_decimal()==a and order.size.as_decimal()==z,"NATIVE_PRECISION")
   fl=(RecordFlag.F_SNAPSHOT.value if snap else 0)|(RecordFlag.F_LAST.value if i==len(levels)-1 else 0)
   deltas.append(OrderBookDelta(ins,action,order,fl,seq,ts,obs))
  # Known source noop update does not mutate levels; no such case is expected in this prefix.
  need(bool(deltas) and deltas[-1].flags&128,"NOOP_OR_EMPTY_BOUNDARY")
  group=OrderBookDeltas(ins,deltas)
  need(group.flags&128 and group.sequence==seq and group.ts_event==ts and group.ts_init==obs and group.is_snapshot==snap,"NATIVE_GROUP")
  b.apply_deltas(group)
  conv=lambda x:{D(str(k)):D(str(v)) for k,v in x.items()}
  checks+=1;level_count+=len(levels)
  if idx+1 in checks_by_count:
   nb,na=conv(b.bids_to_dict()),conv(b.asks_to_dict())
   need(nb==oracle["bid"] and na==oracle["ask"],"BOOK_STATE_PARITY")
   cut=checks_by_count[idx+1]
   need(obs<cut<=times[idx+1],"OBSERVATION_BOUNDARY")
   need(nb and na and max(nb)<min(na),"CROSSED_OR_EMPTY")
   # Source-derived state digest is private; never print it or archive it publicly.
   canonical=sorted((side,str(k),str(v)) for side,x in (("bid",nb),("ask",na)) for k,v in x.items())
   private_states.append(digest(json.dumps(canonical,separators=(",",":")).encode()))
   boundary_results.append({"boundary_index":len(boundary_results)+1,"included_groups":idx+1,"excluded_future_groups":len(times)-idx-1,"visible_level_count":len(nb)+len(na),"native_decimal_exact":True,"strict_observed_time":True})
   checkpoints+=1;max_levels=max(max_levels,len(nb)+len(na))
   if nb and na and max(nb)>=min(na):crossed+=1
 need(checkpoints==2,"CHECKPOINTS")
 dest=pathlib.Path(sys.argv[2])
 with dest.open("x") as f:f.write(json.dumps(private_states))
 return {"status":"PASS_SCOPED_STRICT_OBSERVED_MINUTE_PARITY","boundary_results":boundary_results,"synthetic_controls":controls(),"groups":checks,"source_rows":level_count,"checkpoints":checkpoints,"replay_wall_ns":time.perf_counter_ns()-started,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"unknown_level_deletes":unknown_deletes,"crossed_checkpoints":crossed,"max_visible_levels_at_checkpoints":max_levels,"noop_groups":noops,"native_version":version("nautilus-trader"),"real_orders":0,"market_requests_in_replay":0,"historical_availability":"UNKNOWN","strategy_eligible":False,"formal_m5_m6":"HOLD","raw_exported":False}
try: print(json.dumps(run(),sort_keys=True))
except Exception as e:
 print(json.dumps({"status":"HOLD","failure":str(e) if type(e) is ValueError and re.fullmatch("[A-Z_]+",str(e)) else type(e).__name__,"raw_exported":False},sort_keys=True));raise SystemExit(2)
