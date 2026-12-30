"""Dual-phase daily reference intake; history is a single batch, not prior decisions.
Native authority and source licensing remain caller prerequisites. No I/O or order.
"""
import ast,copy,hashlib,json,math,re,types
from decimal import Decimal
DAY=86400000
SCHEMA="DF_FR_DUAL_PHASE_DAILY_RECEIPT_V1"
R1_SHA="3253778f8322119afc38b43c3303fb1c0b18782c9be1c5b93a6769d41ebd73ff"
CORE_SHA="894b54653c65866de023c10a22a04dd5608408f630aec88b0c0eb63bef44e650"
ROUTE_SHA="63861ec0476569f6b336aabaf35e843bac93a77661680c9cebd1b876747b94eb"
def need(ok,msg):
 if not ok:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def checkpin(x,p):need(type(x)is str and hashlib.sha256(x.encode()).hexdigest()==p,"CODE_PIN")
def pin(x):return type(x)is str and re.fullmatch("[0-9a-f]{64}",x) is not None
def clock(row):
 ks=("received_wall_ms","commit_wall_ms","received_mono_ns","commit_mono_ns")
 need(all(type(row[k])is int and row[k]>=0 for k in ks),"CLOCK_TYPE")
 need(row["received_wall_ms"]<=row["commit_wall_ms"] and row["received_mono_ns"]<row["commit_mono_ns"],"LOCAL_RECEIVE_COMMIT_ORDER")
def before(a,b):
 return a["commit_wall_ms"]<b["received_wall_ms"] and a["commit_mono_ns"]<b["received_mono_ns"]
def rowvalues(r,i,availability):
 need(type(r["index"])is int and r["index"]==i and r["closed"] is True,"CLOSED_INDEX")
 need(type(r["open_ms"])is int and type(r["end_exclusive_ms"])is int and r["open_ms"]>=0 and r["open_ms"]%DAY==0 and r["end_exclusive_ms"]==r["open_ms"]+DAY,"SOURCE_DAY")
 need(type(r["ohlc"])is list and len(r["ohlc"])==4,"OHLC")
 vs=[]
 for x in r["ohlc"]+[r["base_qty"]]:
  need(type(x)is str and 0<len(x)<=48,"DECIMAL_STRING")
  try:v=Decimal(x)
  except Exception:raise ValueError("VALUE")
  need(v.is_finite() and 0<=v<=Decimal("1e15"),"VALUE")
  f=float(v);need(math.isfinite(f) and (v==0 or f>0),"FLOAT_RANGE");vs.append(f)
 o,h,l,c,q=vs
 need(0<l<=min(o,c)<=max(o,c)<=h and q>=0,"OHLCV")
 return {"index":i,"close_ms":r["end_exclusive_ms"],"available_ms":availability,"open":o,"high":h,"low":l,"close":c,"base_qty":q}
def validate_receipt(receipt,expected_digest,expected_binding):
 need(type(receipt)is dict and set(receipt)=={"schema","binding","history","live"} and receipt["schema"]==SCHEMA,"RECEIPT_SCHEMA")
 need(pin(expected_digest) and dig(receipt)==expected_digest,"EXTERNAL_RECEIPT_PIN")
 b=receipt["binding"];need(canon(b)==canon(expected_binding),"EXTERNAL_BINDING_PIN")
 need(type(b)is dict and set(b)=={"source_id","venue","instrument","product","timeframe_seconds","base_unit","boot_id","source_epoch","clock_state","source_lock_sha256","history_batch_sha256"},"BINDING_FIELDS")
 need(all(type(b[k])is str and 0<len(b[k])<=256 for k in set(b)-{"timeframe_seconds"}),"BINDING_TYPE")
 need(b["product"]=="SPOT" and type(b["timeframe_seconds"]) is int and b["timeframe_seconds"]==86400 and b["base_unit"]=="base_qty","PRODUCT_CADENCE")
 need(b["clock_state"] in ("ARTIFICIAL_ARRIVAL_ONLY","ARRIVAL_ONLY_ABSOLUTE_HOLD","QUALIFIED_SAME_BOOT"),"CLOCK_HOLD")
 need(pin(b["source_lock_sha256"]) and pin(b["history_batch_sha256"]),"SOURCE_PIN")
 h=receipt["history"];live=receipt["live"];common={"index","open_ms","end_exclusive_ms","closed","ohlc","base_qty"}
 need(type(h)is dict and set(h)=={"schema","source_id","venue","instrument","product","timeframe_seconds","base_unit","boot_id","source_epoch","source_batch_id","source_batch_sha256","received_wall_ms","commit_wall_ms","received_mono_ns","commit_mono_ns","rows"} and h["schema"]=="HISTORY_SINGLE_BATCH_WARMUP_ONLY","HISTORY_SCHEMA")
 for k in ("source_id","venue","instrument","product","timeframe_seconds","base_unit","boot_id","source_epoch"):need(h[k]==b[k],"HISTORY_BINDING")
 need(type(h["source_batch_id"])is str and len(h["source_batch_id"])>0 and pin(h["source_batch_sha256"]) and dig(h)==b["history_batch_sha256"],"HISTORY_BATCH_PIN")
 clock(h);need(type(h["rows"])is list and 28<=len(h["rows"])<=999 and type(live)is list and len(h["rows"])+len(live)<=1000,"FRAME_BUDGET")
 rows=[];last=None
 for i,r in enumerate(h["rows"]):
  need(type(r)is dict and set(r)==common,"HISTORICAL_ROW_NO_INDIVIDUAL_TIMESTAMPS")
  if last is not None:need(last["end_exclusive_ms"]==r["open_ms"],"HISTORY_GAP")
  rows.append(rowvalues(r,i,h["commit_wall_ms"]));last=r
 if b["clock_state"]=="QUALIFIED_SAME_BOOT":need(last["end_exclusive_ms"]<h["received_wall_ms"],"HISTORY_ABSOLUTE_CLOCK")
 prior=h
 for i,r in enumerate(live,len(rows)):
  need(type(r)is dict and set(r)==common|{"source_id","boot_id","source_epoch","received_wall_ms","commit_wall_ms","received_mono_ns","commit_mono_ns"},"LIVE_FIELDS")
  for k in ("source_id","boot_id","source_epoch"):need(r[k]==b[k],"LIVE_EPOCH_OR_SOURCE_CHANGE")
  clock(r);need(before(prior,r),"LIVE_CLOCK_RESET_OR_OVERLAP")
  need(last["end_exclusive_ms"]==r["open_ms"],"HISTORY_LIVE_GAP_OR_LIVE_GAP")
  if b["clock_state"]=="QUALIFIED_SAME_BOOT":need(r["end_exclusive_ms"]<r["received_wall_ms"]<=r["commit_wall_ms"]<r["end_exclusive_ms"]+DAY,"LIVE_ABSOLUTE_CLOCK")
  rows.append(rowvalues(r,i,r["commit_wall_ms"]));last=r;prior=r
 return copy.deepcopy(b),rows
def once(text,old,new):
 need(text.count(old)==1,"PATCH_ANCHOR:"+old[:40]);return text.replace(old,new,1)
def exact_core(source,expected,name):
 checkpin(source,expected);need(expected==CORE_SHA,"CORE_PIN")
 # Same-clock comparison only for arrival-only. Cross-domain deadline left intact in qualified scope.
 text=once(source,'self._rows[i]["available_ms"]<decision<self._rows[i]["close_ms"]+DAY','self._rows[i]["available_ms"]<decision and (self.scope.get("clock_state")!="QUALIFIED_SAME_BOOT" or decision<self._rows[i]["close_ms"]+DAY)')
 m=types.ModuleType(name);exec(compile(text,name,"exec"),m.__dict__);return m
def history_count(receipt):return len(receipt["history"]["rows"])
def witness(receipt,i):
 n=history_count(receipt)
 need(type(i)is int and n<=i<n+len(receipt["live"]),"HISTORICAL_WARMUP_NO_LIVE_WITNESS")
 return copy.deepcopy(receipt["live"][i-n])
def prefix(receipt,i):
 n=history_count(receipt);need(n<=i<n+len(receipt["live"]),"LIVE_PREFIX_ONLY")
 return {"schema":SCHEMA,"binding":receipt["binding"],"history":receipt["history"],"live":receipt["live"][:i-n+1]}
def build_module(r1raw):
 checkpin(r1raw,R1_SHA)
 # Reuse exact R1 source-bound computation/typed descriptors/recipe/feature availability.
 c=once(r1raw,'SCHEMA="DF_FR_DAILY_VERIFIED_RECEIPT_V1"','SCHEMA="DF_FR_DUAL_PHASE_DAILY_RECEIPT_V1"')
 start=c.index("def validate_receipt(");end=c.index("def extract_bank(",start)
 c=c[:start]+c[end:]
 c=once(c,'core=source_module(core_source,CORE_SHA,"verified_core")','core=exact_core(core_source,CORE_SHA,"verified_core")')
 c=once(c,'"REFERENCE_COMPUTE_ONLY_NATIVE_ADMISSION_NOT_RUN"','"DUAL_PHASE_REFERENCE_ONLY_NATIVE_AUTHORITY_REQUIRED"')
 c=once(c,'need(type(i)is int and 0<=i<self.n,"WITNESS_INDEX");return copy.deepcopy(self._receipt["rows"][i])','return dual_witness(self._receipt,i)')
 c=once(c,'w["commit_wall_ms"]<decision_ms<w["end_exclusive_ms"]+DAY','w["commit_wall_ms"]<decision_ms and (binding["clock_state"]!="QUALIFIED_SAME_BOOT" or decision_ms<w["end_exclusive_ms"]+DAY)')
 c=once(c,'dig({"schema":SCHEMA,"binding":binding,"rows":self._receipt["rows"][:i+1]})','dig(dual_prefix(self._receipt,i))')
 c=once(c,'decision_mono_ns<self.witness(i+1)["received_mono_ns"]','decision_mono_ns<self.witness(i+1)["received_mono_ns"] and decision_ms<self.witness(i+1)["received_wall_ms"]')
 c=once(c,'v["decision_mono_ns"]<new.witness(i+1)["received_mono_ns"]','v["decision_mono_ns"]<new.witness(i+1)["received_mono_ns"] and v["decision_ms"]<new.witness(i+1)["received_wall_ms"]')
 c=once(c,'out["absolute_clock"]=binding["clock_state"]','out["absolute_clock"]=binding["clock_state"];out["historical_feature_warmup_only"]=history_count(self._receipt);out["historical_strategy_feedback_allowed"]=False')
 c=once(c,'len(receipt["rows"])>len(old["rows"]) and canon(receipt["rows"][:len(old["rows"])])==canon(old["rows"])','canon(receipt["history"])==canon(old["history"]) and len(receipt["live"])==len(old["live"])+1 and canon(receipt["live"][:-1])==canon(old["live"])')
 m=types.ModuleType("dual_intake")
 m.__dict__.update(validate_receipt=validate_receipt,exact_core=exact_core,dual_witness=witness,dual_prefix=prefix,history_count=history_count)
 exec(compile(c,"exact_R1_narrow_dual_adapter","exec"),m.__dict__)
 return m
def build_route(route_raw):
 checkpin(route_raw,ROUTE_SHA)
 c=once(route_raw,'row["commit_wall_ms"]<decision_wall_ms<=commit_wall_ms<row["end_exclusive_ms"]+86400000','row["commit_wall_ms"]<decision_wall_ms<=commit_wall_ms and (self.scope.get("clock_state")!="QUALIFIED_SAME_BOOT" or commit_wall_ms<row["end_exclusive_ms"]+86400000)')
 # All locks and settlements are still validated by source-local witness; history cannot provide a future outcome.
 m=types.ModuleType("dual_route");exec(compile(c,"exact_V4_arrival_only_clock_seam","exec"),m.__dict__);return m
