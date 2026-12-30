"""Source-bound current multidimensional state, deterministic synthetic daily + completed 7-day aggregates.
No forecasting, external input bank, native authority or orders."""
import hashlib,json,math,copy,numpy as np
DAY=86400000
FIT=24
MAX_ACTIVE=12
MAX_PC=4
SCHEMA="DF_FR_CAUSAL_STATE_V3"
SCOPE={"venue":"SYNTHETIC_ONLY","instrument":"SYNTHETIC.R3.DAILY","product":"SYNTHETIC_SPOT_BASE_QUANTITY_DAILY_ONLY","timeframe_seconds":86400}
def need(v,m):
 if not v:raise ValueError(m)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def sourceset(r3,sources,desc):
 # Validate exact pinned R3 upstream bytes, not a caller's self-declared feature hash.
 env,pins=r3.load(sources);entries=r3.catalog(pins,r3.source_descriptors(desc))
 return env,pins,entries
def aggregate_features(rows):
 # 7 consecutive fixture-day closes per block, not exchange calendar weeks.
 # Any incomplete ending block is unknown; last completed block carries forward with its true receipt.
 weekly=[]
 for start in range(0,len(rows)-6,7):
  rs=rows[start:start+7];close=rs[-1]["close"]
  rec={"start":start,"end":start+6,"available_ms":max(x["available_ms"] for x in rs),"close":close,
       "range":(max(x["high"] for x in rs)-min(x["low"] for x in rs))/close,"qty":sum(x["base_qty"] for x in rs)}
  weekly.append(rec)
 specs={}
 for key,unit,formula in [("week.roc2","dimensionless_return","two complete 7-day block close ratios minus one"),("week.range","dimensionless_return","complete 7-day block high-low divided by block close"),("week.qty","base_qty","sum base quantities of complete 7-day block")]:
  meta={"name":key,"unit":unit,"formula":formula,"cadence_seconds":7*86400,"scope":SCOPE,"source":"R3 exact synthetic fixture closed rows","version":SCHEMA,"availability":"max block actual receipts"}
  specs[key]={**meta,"identity":dig(meta)}
 vals={}
 for i in range(len(rows)):
  j=(i+1)//7-1
  vals[i]={}
  for k,d in specs.items():
   v=None;avail=None
   if j>=0:
    w=weekly[j];avail=w["available_ms"]
    v=w["range"] if k=="week.range" else w["qty"] if k=="week.qty" else (w["close"]/weekly[j-2]["close"]-1 if j>=2 else None)
   vals[i][k]={"value":v,"available_ms":avail,"unit":d["unit"],"descriptor_id":d["identity"],"cadence_seconds":d["cadence_seconds"]}
 return specs,vals
class StateSession:
 def __init__(self,r3,sources,desc,seed,n):
  need(type(seed)is int and type(n)is int and 64<=n<=1000,"FIXTURE_SCOPE")
  self._r3=r3;self.env,pins,entries=sourceset(r3,sources,desc);self._pins=pins;self._entries=entries
  self._rows=r3.fixture(seed,n);r3.validate_rows(self._rows);self._bank=r3.bank(self._rows,self.env,self._entries)
  self.seed=seed;self.n=n;self.scope={**SCOPE,"seed":seed,"source_id":dig({"seed":seed,"n":n,"fixture_version":r3.GRAMMAR})}
  self._agg_specs,self._agg=aggregate_features(self._rows)
  self._eligible=tuple(sorted([k for k,v in entries.items() if v["kind"]=="indicator"]+list(self._agg_specs)))
  self._features={i:self._feature_at(i) for i in range(n)}
  # Fixed broad eligibility; all units preserved and independently scaled, constants never sensed.
  self._recipes=[];self._records={};self._cal={};self._lineage=[]
  self._new_recipe(None,[],0,None)
 @property
 def rows(self):return copy.deepcopy(self._rows)
 @property
 def entries(self):return copy.deepcopy(self._entries)
 @property
 def bank(self):return copy.deepcopy(self._bank)
 @property
 def eligible(self):return self._eligible
 def _feature_at(self,i):
  out={}
  for k in self._eligible:
   if k in self._agg_specs:out[k]=copy.deepcopy(self._agg[i][k]);continue
   d=self._entries[k];need(d["timeframe_seconds"]==DAY//1000 and d["product"]==SCOPE["product"],"PINNED_FEATURE_SCOPE")
   out[k]={"value":self._bank[k][i],"available_ms":self._rows[i]["available_ms"],"unit":d["unit"],"descriptor_id":d["identity"],"cadence_seconds":DAY//1000}
  return out
 def _new_recipe(self,parent,priority,effective,reason):
  rec={"schema":SCHEMA,"scope":self.scope,"parent":parent,"priority":list(priority),"effective_index":effective,
       "eligible_descriptors":{k:(self._entries[k]["identity"] if k in self._entries else self._agg_specs[k]["identity"]) for k in self._eligible},
       "calibration":"previous 24 complete daily snapshots; z-score, abs correlation <=.95, max12, SVD sign fixed, rank max4",
       "uncertainty":"synthetic readiness: max abs standardized coordinate>6 / reconstruction rmse>3 or missing; no forecast",
       "reason":reason}
  rec["id"]=dig(rec);self._recipes.append(rec);return rec
 def _recipe(self,i):return next(q for q in reversed(self._recipes) if i>=q["effective_index"])
 def _select(self,i,decision,rec):
  current=self._features[i]
  if i<FIT:return None,"WARMUP",{}
  train=list(range(i-FIT,i));missing={};valid={}
  for k in self._eligible:
   f=[self._features[j][k] for j in train]+[current[k]]
   if any(x["value"] is None or x["available_ms"] is None or not x["available_ms"]<decision for x in f):
    missing[k]="MISSING_OR_NOT_AVAILABLE";continue
   a=np.array([x["value"] for x in f[:-1]],dtype=float)
   if not np.isfinite(a).all() or not math.isfinite(f[-1]["value"]):missing[k]="NONFINITE";continue
   sd=float(a.std())
   if sd<=1e-12:missing[k]="CONSTANT_OR_DEGENERATE";continue
   valid[k]=(float(a.mean()),sd,(a-a.mean())/sd)
  ordered=list(dict.fromkeys(rec["priority"]+sorted(valid)))
  selected=[]
  for k in ordered:
   if k not in valid:continue
   v=valid[k][2]
   if any(abs(float(np.dot(v,valid[x][2])/FIT))>.95 for x in selected):missing[k]="REDUNDANT_CORRELATION";continue
   if len(selected)>=MAX_ACTIVE:missing[k]="ACTIVE_BUDGET";continue
   selected.append(k)
  if len(selected)<2:return None,"INSUFFICIENT_DIMENSIONS",missing
  A=np.column_stack([valid[k][2] for k in selected]);_,s,Vt=np.linalg.svd(A,full_matrices=False)
  # At an unresolved singular-value boundary do not invent a stable principal direction.
  rank=int(np.sum(s>1e-10));p=min(MAX_PC,rank)
  if p<1:return None,"DEGENERATE_PROJECTION",missing
  if any(abs(s[j]-s[j+1])<=1e-9*max(1.,s[j]) for j in range(min(p,len(s)-1))):return None,"AMBIGUOUS_SVD",missing
  V=Vt[:p].copy()
  for v in V:
   j=int(np.argmax(np.abs(v)))
   if v[j]<0:v*=-1
  center=[valid[k][0] for k in selected];scale=[valid[k][1] for k in selected]
  z=np.array([(current[k]["value"]-m)/sd for k,m,sd in zip(selected,center,scale)])
  proj=V@z;err=float(np.sqrt(np.mean((z-V.T@proj)**2)));ma=float(np.max(np.abs(z)));drift=(err>3 or ma>6)
  return {"columns":selected,"center":center,"scale":scale,"basis":V.tolist(),"singular_values":s[:p].tolist(),"coords":proj.tolist(),"reconstruction_rmse":err,"max_abs_z":ma,"drift":drift,"start_index":train[0],"end_index":train[-1],"rank":rank},"VALID" if not drift else "DRIFT_UNKNOWN",missing
 def snapshot(self,i,decision_ms=None):
  need(type(i)is int and 0<=i<self.n,"INDEX")
  decision=self._rows[i]["available_ms"]+1 if decision_ms is None else decision_ms
  need(type(decision)is int and self._rows[i]["available_ms"]<decision<self._rows[i]["close_ms"]+DAY,"DECISION_CLOCK")
  if i in self._records:
   old=self._records[i];need(old["decision_ms"]==decision,"SNAPSHOT_CONFLICT");return copy.deepcopy(old)
  need(not self._records or i>max(self._records),"NO_RETROACTIVE_STATE")
  rec=self._recipe(i);cal,status,miss=self._select(i,decision,rec)
  feats=copy.deepcopy(self._features[i]);need(all(f["available_ms"] is None or f["available_ms"]<decision for f in feats.values()),"FEATURE_CLOCK")
  selected=[] if cal is None else cal["columns"]
  out={"schema":SCHEMA,"scope":self.scope,"recipe_id":rec["id"],"index":i,"decision_ms":decision,
       "available_ms":max(f["available_ms"] for f in feats.values() if f["available_ms"] is not None),
       "status":status,"valid":status=="VALID","features":feats,"selected_feature_ids":selected,
       "selected_features":[k for k in selected if k in self._entries],"vector":[] if cal is None else cal["coords"],
       "uncertainty":{"missing_count":sum(v in ("MISSING_OR_NOT_AVAILABLE","NONFINITE") for v in miss.values()),"exclusions":miss,"drift":None if cal is None else cal["drift"],
                      "reconstruction_rmse":None if cal is None else cal["reconstruction_rmse"],"max_abs_z":None if cal is None else cal["max_abs_z"]},
       "calibration":cal}
  out["identity"]=dig(out);out["snapshot_id"]=out["identity"];self._records[i]=copy.deepcopy(out);self._cal[i]=cal
  return copy.deepcopy(out)
 def _record(self,a):
  need(type(a)is dict and type(a.get("index"))is int and a["index"] in self._records and canon(a)==canon(self._records[a["index"]]),"SNAPSHOT_BIND")
  return self._records[a["index"]]
 def distance(self,current,prior):
  a,b=self._record(current),self._record(prior)
  if not a["valid"] or not b["valid"] or a["recipe_id"]!=b["recipe_id"] or a["index"]<=b["index"]:return None
  cal=self._cal[a["index"]];z=[]
  for k,m,s in zip(cal["columns"],cal["center"],cal["scale"]):
   f=b["features"][k]
   if f["value"] is None or f["available_ms"]>=a["decision_ms"]:return None
   z.append((f["value"]-m)/s)
  # Compare both raw snapshots under the *same current* past-only basis; no cross-fit coordinate compare.
  p=np.array(cal["basis"])@np.array(z)
  return float(np.linalg.norm(np.array(cal["coords"])-p)/math.sqrt(len(p)))
 def propose_mutation(self,i,feedback):
  need(type(i)is int and i in self._records and i==max(self._records),"STATE_NOT_CURRENT")
  cur=self._records[i];old=self._recipe(i)
  if not cur["valid"] or len(self._lineage)>=2 or (self._lineage and i-self._lineage[-1]["at_index"]<12):return None
  need(type(feedback)is list,"FEEDBACK_TYPE");used=[];seen=set()
  for e in feedback:
   need(type(e)is dict and set(e)=={"snapshot_id","origin_index","available_ms","net","candidate_id"},"FEEDBACK_FIELDS")
   j=e["origin_index"];av=e["available_ms"]
   need(type(j)is int and 0<=j<self.n-2 and type(av)is int and av==self._rows[j+2]["available_ms"],"FEEDBACK_CLOCK_BIND")
   if av>=cur["decision_ms"]:continue
   need(j in self._records and self._records[j]["snapshot_id"]==e["snapshot_id"],"FEEDBACK_SNAPSHOT_BIND")
   need(type(e["candidate_id"])is str and len(e["candidate_id"])==64 and all(c in "0123456789abcdef" for c in e["candidate_id"]),"CANDIDATE_ID")
   key=(j,e["candidate_id"]); need(key not in seen,"DUP_FEEDBACK");seen.add(key)
   need(type(e["net"]) in (float,int) and math.isfinite(e["net"]),"FEEDBACK_NET")
   if self._records[j]["recipe_id"]==old["id"] and self._records[j]["valid"]:used.append((self._records[j],copy.deepcopy(e)))
  groups={}
  for state,e in used:
   groups.setdefault(e["origin_index"],[]).append((state,e))
  unique=[]
  for j,g in sorted(groups.items()):
   unique.append((g[0][0],sum(e["net"] for _,e in g)/len(g)))
  if len(unique)<8:return None
  # Candidate feedback net values are from the internal integrated economic runner, not verified external authority.
  # Promote one omitted yet eligible dimension based on observed correlation with matured net; no causal claim.
  scores={}
  for k in self._eligible:
   if k in cur["selected_feature_ids"]:continue
   pairs=[(s["features"][k]["value"],avg) for s,avg in unique if s["features"][k]["value"] is not None]
   if len(pairs)<8:continue
   x,y=np.array(pairs).T
   if x.std()<=1e-12 or y.std()<=1e-12:continue
   q=float(abs(np.corrcoef(x,y)[0,1]))
   if math.isfinite(q):scores[k]=q
  if not scores:return None
  k=sorted(scores,key=lambda v:(-scores[v],v))[0]
  event={"at_index":i,"decision_ms":cur["decision_ms"],"parent":old["id"],"promoted":k,"correlation_abs":scores[k],"feedback_count":len(used),"distinct_mature_origins":len(unique),"origin_equal_weight":True,
         "feedback_ids":[dig(e) for _,e in used],"scores":scores,"scope":"SYNTHETIC_HEURISTIC_NOT_ECONOMIC_VALIDATION"}
  rec=self._new_recipe(old["id"],[k]+old["priority"],i+1,event)
  out={**event,"child":rec["id"],"effective_index":i+1};out["identity"]=dig(out);self._lineage.append(out);return copy.deepcopy(out)
 @property
 def lineage(self):return copy.deepcopy(self._lineage)
def build(r3,sources,desc,seed=3031,n=128):
 return StateSession(r3,sources,desc,seed,n)
