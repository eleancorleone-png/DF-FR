"""Pure source-bound daily SPOT computation seam. Native receipt authentication is an external prerequisite.
No market fetch, I/O, order, authority, or frozen sample. Actual timestamps never normalized to synthetic clock."""
import ast,copy,hashlib,json,math,types,re
from decimal import Decimal
DAY=86400000
R3_SHA="7062a4309f7d3982e1879659e08fc2bf684a579d5b312af1bf65b55727571e76"
CORE_SHA="894b54653c65866de023c10a22a04dd5608408f630aec88b0c0eb63bef44e650"
SCHEMA="DF_FR_DAILY_VERIFIED_RECEIPT_V1"
def need(v,m):
 if not v:raise ValueError(m)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def source_module(raw,expected,name):
 need(type(raw)is str and hashlib.sha256(raw.encode()).hexdigest()==expected,"SOURCE_CODE_PIN")
 m=types.ModuleType(name);exec(compile(raw,name,"exec"),m.__dict__);return m
def validate_receipt(receipt,expected_digest,expected_binding):
 need(type(receipt)is dict and set(receipt)=={"schema","binding","rows"} and receipt["schema"]==SCHEMA,"RECEIPT_SCHEMA")
 # Expected digest and binding MUST be independently supplied by the native caller after verifying its private source.
 # This checks byte/identity agreement, not authentication of a self-issued lock or actual exchange data.
 need(type(expected_digest)is str and len(expected_digest)==64 and dig(receipt)==expected_digest,"EXTERNAL_RECEIPT_PIN")
 b=receipt["binding"];need(canon(b)==canon(expected_binding),"EXTERNAL_BINDING_PIN")
 need(type(b)is dict and set(b)=={"source_id","venue","instrument","product","timeframe_seconds","base_unit","boot_id","clock_state","source_lock_sha256"},"BINDING_FIELDS")
 need(all(type(b[k])is str and 0<len(b[k])<=256 for k in set(b)-{"timeframe_seconds"}),"BINDING_VALUE")
 need(b["product"]=="SPOT" and type(b["timeframe_seconds"]) is int and b["timeframe_seconds"]==86400 and b["base_unit"]=="base_qty","UNSUPPORTED_PRODUCT_OR_CADENCE")
 need(b["clock_state"] in ("ARTIFICIAL_SAME_BOOT","QUALIFIED_SAME_BOOT"),"CLOCK_QUALIFICATION_HOLD")
 need(len(b["source_lock_sha256"])==64 and re.fullmatch("[0-9a-f]{64}",b["source_lock_sha256"]) is not None,"SOURCE_LOCK_PIN")
 raw=receipt["rows"];need(type(raw)is list and 28<=len(raw)<=1000,"FRAME_COUNT")
 rows=[];last=None
 for i,r in enumerate(raw):
  need(type(r)is dict and set(r)=={"index","open_ms","end_exclusive_ms","received_wall_ms","received_mono_ns","commit_wall_ms","commit_mono_ns","closed","ohlc","base_qty"},"ROW_FIELDS")
  need(type(r["index"])is int and r["index"]==i and r["closed"] is True,"CLOSED_INDEX")
  need(all(type(r[k])is int and r[k]>=0 for k in ("open_ms","end_exclusive_ms","received_wall_ms","received_mono_ns","commit_wall_ms","commit_mono_ns")),"CLOCK_TYPE")
  need(r["open_ms"]%DAY==0 and r["end_exclusive_ms"]==r["open_ms"]+DAY,"DAILY_CLOSE")
  need(r["end_exclusive_ms"]<r["received_wall_ms"]<=r["commit_wall_ms"]<r["end_exclusive_ms"]+DAY and r["received_mono_ns"]<r["commit_mono_ns"],"RECEIVE_COMMIT_ORDER")
  if last is not None:
   need(last["end_exclusive_ms"]==r["open_ms"] and last["commit_mono_ns"]<r["received_mono_ns"] and last["commit_wall_ms"]<r["received_wall_ms"],"GAP_OR_CLOCK_RESET")
  need(type(r["ohlc"])is list and len(r["ohlc"])==4,"OHLC")
  values=[]
  for x in r["ohlc"]+[r["base_qty"]]:
   need(type(x)is str and 0<len(x)<=48,"DECIMAL_STRING")
   try:v=Decimal(x)
   except Exception:raise ValueError("VALUE")
   need(v.is_finite() and 0<=v<=Decimal("1e15"),"VALUE")
   f=float(v);need(math.isfinite(f) and (v==0 or f>0),"FLOAT_RANGE")
   values.append(f)
  o,h,l,c,q=values;need(0<l<=min(o,c)<=max(o,c)<=h and q>=0,"OHLCV")
  rows.append({"index":i,"close_ms":r["end_exclusive_ms"],"available_ms":r["commit_wall_ms"],"open":o,"high":h,"low":l,"close":c,"base_qty":q});last=r
 return copy.deepcopy(b),rows
def extract_bank(r3_source,r3,rows,env,entries):
 # Compile the pinned exact original bank function. Only its global validation binding is replaced.
 # No mathematical/source implementation copied or edited; actual rows already checked with external source binding.
 tree=ast.parse(r3_source);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="bank"]
 need(len(nodes)==1 and isinstance(nodes[0].body[0],ast.Expr) and isinstance(nodes[0].body[0].value,ast.Call) and isinstance(nodes[0].body[0].value.func,ast.Name) and nodes[0].body[0].value.func.id=="validate_rows","BANK_VALIDATION_SEAM")
 rowpin=dig(rows)
 def verified_rows(x):need(x is rows and dig(x)==rowpin,"VERIFIED_ROW_OBJECT")
 ctx=dict(r3.__dict__);ctx["validate_rows"]=verified_rows
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned-R3-exact-bank","exec"),ctx)
 return ctx["bank"](rows,env,entries)
def build_from_receipt(r3_source,core_source,sources,desc,receipt,expected_digest,expected_binding):
 binding,rows=validate_receipt(receipt,expected_digest,expected_binding)
 r3=source_module(r3_source,R3_SHA,"verified_r3");core=source_module(core_source,CORE_SHA,"verified_core")
 class ReceiptSession(core.StateSession):
  def __init__(self):
   self._r3=r3;self.env,pins,entries=core.sourceset(r3,sources,desc);self._pins=pins
   self._rows=rows;self._receipt=copy.deepcopy(receipt);self._receipt_digest=expected_digest
   self._entries=entries;self._bank=extract_bank(r3_source,r3,self._rows,self.env,entries)
   self.n=len(rows);self.seed=None
   # Source context remains stable across verified receipt extension. Native private lock/digest never exported.
   self.scope={**binding,"source_scope":"REFERENCE_COMPUTE_ONLY_NATIVE_ADMISSION_NOT_RUN"}
   self._agg_specs,self._agg=core.aggregate_features(self._rows)
   self._state_entries={}
   for k,d in entries.items():
    if d["kind"]!="indicator":continue
    meta={**d,"product":binding["product"],"source_scope":self.scope,"original_r3_identity":d["identity"]}
    meta.pop("identity");meta["identity"]=dig(meta);self._state_entries[k]=meta
   for k,d in list(self._agg_specs.items()):
    meta={k1:v for k1,v in d.items() if k1!="identity"};meta["scope"]=self.scope;meta["source"]="verified complete consecutive UTC day rows";meta["original_aggregate_identity"]=d["identity"];meta["identity"]=dig(meta);self._agg_specs[k]=meta
    for i in self._agg:self._agg[i][k]["descriptor_id"]=meta["identity"]
   self._eligible=tuple(sorted(list(self._state_entries)+list(self._agg_specs)))
   self._features={i:self._feature_at(i) for i in range(self.n)}
   # Rebind _entries used by state's recipe identity to typed actual-domain descriptors, while retaining exact R3 computational catalog.
   self._computational_entries=self._entries;self._entries=self._state_entries
   self._recipes=[];self._records={};self._cal={};self._lineage=[]
   self._new_recipe(None,[],0,None)
  @property
  def entries(self):return copy.deepcopy(self._computational_entries)
  @property
  def state_entries(self):return copy.deepcopy(self._state_entries)
  @property
  def binding(self):return copy.deepcopy(binding)
  @property
  def receipt(self):return copy.deepcopy(self._receipt)
  def witness(self,i):
   need(type(i)is int and 0<=i<self.n,"WITNESS_INDEX");return copy.deepcopy(self._receipt["rows"][i])
  receipt_row=witness
  def _feature_at(self,i):
   out={}
   for k in self._eligible:
    if k in self._agg_specs:out[k]=copy.deepcopy(self._agg[i][k]);continue
    d=self._state_entries[k];out[k]={"value":self._bank[k][i],"available_ms":self._rows[i]["available_ms"],"unit":d["unit"],"descriptor_id":d["identity"],"cadence_seconds":86400}
   return out
  def snapshot(self,i,decision_ms=None,decision_mono_ns=None):
   w=self.witness(i)
   need(type(decision_ms)is int and type(decision_mono_ns)is int and w["commit_wall_ms"]<decision_ms<w["end_exclusive_ms"]+DAY and w["commit_mono_ns"]<decision_mono_ns,"ACTUAL_CLOCK_WITNESS")
   if i+1<self.n:need(decision_mono_ns<self.witness(i+1)["received_mono_ns"],"DECISION_AFTER_NEXT_RECEIVE")
   if i in self._records:
    old=self._records[i];need(old["decision_ms"]==decision_ms and old["decision_mono_ns"]==decision_mono_ns,"SNAPSHOT_CONFLICT");return copy.deepcopy(old)
   out=super().snapshot(i,decision_ms)
   # Feature availability remains actual fsync wall time; separate monotonic witness and boot/source identity.
   out.pop("identity");out.pop("snapshot_id");out["decision_mono_ns"]=decision_mono_ns
   out["source_receipt_pin"]=dig({"schema":SCHEMA,"binding":binding,"rows":self._receipt["rows"][:i+1]});out["source_row_commit_mono_ns"]=w["commit_mono_ns"];out["absolute_clock"]=binding["clock_state"]
   out["identity"]=dig(out);out["snapshot_id"]=out["identity"];self._records[i]=copy.deepcopy(out)
   return copy.deepcopy(out)
  def propose_mutation(self,i,feedback):
   # Parent method exact source identity/order; available_ms is actual committed-row wall witness.
   return super().propose_mutation(i,feedback)
 return ReceiptSession()
def extend_verified_receipt(session,r3_source,core_source,sources,desc,receipt,expected_digest,expected_binding):
 # Pure bounded append, no mutation of parent. Exact old rows and source binding required.
 need(canon(session.binding)==canon(expected_binding),"EXTENSION_BINDING")
 old=session.receipt
 need(len(receipt["rows"])>len(old["rows"]) and canon(receipt["rows"][:len(old["rows"])])==canon(old["rows"]),"EXTENSION_PREFIX")
 new=build_from_receipt(r3_source,core_source,sources,desc,receipt,expected_digest,expected_binding)
 need(canon(new.scope)==canon(session.scope),"EXTENSION_SCOPE")
 before=session.bank;after=new.bank
 need(set(before)==set(after) and all(before[k]==after[k][:session.n] for k in before),"BANK_PREFIX")
 need(all(new._features[i]==session._features[i] for i in range(session.n)),"FEATURE_PREFIX")
 for i,v in session._records.items():
  if i+1<new.n:need(v["decision_mono_ns"]<new.witness(i+1)["received_mono_ns"],"EXTENSION_DECISION_CLOCK")
 new._records=copy.deepcopy(session._records);new._cal=copy.deepcopy(session._cal);new._recipes=copy.deepcopy(session._recipes);new._lineage=copy.deepcopy(session._lineage)
 return new
