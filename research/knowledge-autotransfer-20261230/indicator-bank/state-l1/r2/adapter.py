"""Only synthetic source-backed fixed L1 state/matching bridge, not market or executable routing."""
import ast,hashlib,json,random
from decimal import Decimal as D, localcontext
REF="e4b2b5b3512ae13e6630db03db212f9abdb5c875"
PINS={"state":("research/mrl-windows-02-binance-20261226/state-rules-engine.py","40ebd5ee5b537ffda7fc16d19ec723a82ddc677d"),"match_fixture":("research/ket-20261229/ket01-research-runtime/candidate/src/df_fr_runtime/match_fixture.py","e2ed6dc3d024007c5e7219f1de1c90f9985742f0"),"registry":("research/ket-20261229/ket01-research-runtime/candidate/src/df_fr_runtime/registry.py","8960008e7e7b84af394df90437c9ae1d2148578c"),"ebr05":("research/ebr-20261228/ebr05-market-state-routing/ebr05_compute.py","10509e9e0c99cdd2db5403d5dac62c36f842eb7e")}
HOUR=3600000
SCOPE={"venue":"SYNTHETIC_ONLY","instrument":"SYNTHETIC.L1_STATE_FIXTURE","product":"SYNTHETIC_SPOT_CLOSE_ONLY","timeframe_seconds":3600,"qualification":"NOT_EVALUATED"}
RULES=("cash","hold","sma_12_48","momentum_24h","lagged_state_hold_cash","lagged_state_hold_sma")
def need(v,msg):
 if not v:raise ValueError(msg)
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(v):return hashlib.sha256(canon(v)).hexdigest()
def blob(v):
 b=v.encode();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def load(sources):
 need(set(sources)==set(PINS),"SOURCE_SET")
 meta={}
 for k,(path,sha) in PINS.items():
  need(blob(sources[k])==sha,"SOURCE_BLOB_PIN")
  meta[k]={"blob":sha,"path":path,"ref":"e876a64773061024e777ac963b613c2c7fc0f538" if k=="ebr05" else REF,"sha256":hashlib.sha256(sources[k].encode()).hexdigest(),"executed":k=="state"}
 tree=ast.parse(sources["state"])
 run=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=="run"][0]
 loop=[f for f in run.body if isinstance(f,ast.For)][0]
 nodes=[f for f in loop.body if isinstance(f,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ("up","desired") for t in f.targets)]
 need(len(nodes)==2 and [n.targets[0].id for n in nodes]==["up","desired"],"FIXED_SOURCE_ASSIGNMENT")
 # Selected exact pure assignments only: no old price loader, file, economics, orders.
 modu=ast.Module(body=nodes,type_ignores=[]);code=compile(modu,"pinned-L1-state-pure-assignments","exec")
 def decision(prior,rule):
  need(rule in RULES and len(prior)==48,"RULE_OR_PRIOR")
  loc={"prior":prior,"rule":rule}
  with localcontext() as ctx:
   ctx.prec=40;exec(code,{"__builtins__":{"sum":sum}},loc)
  return loc["up"],loc["desired"]
 return meta,decision
def descriptor(meta,id,unit,expr):
 d={"id":id,"version":"L1_STATE_SYNTH_HOURLY_V1","source_blob":meta["state"]["blob"],"scope":dict(SCOPE),"unit":unit,"input":"48 contiguous prior closed prices known strictly before decision","math":expr,"causal_availability":"max actual prior row availability","warmup_frames":48,"incremental":"NOT_VERIFIED"}
 d["identity"]=dig(d);return d
def catalog(meta):
 return {d["id"]:d for d in (descriptor(meta,"L1_prior_47_interval_direction","state_bool","prior[-1]>prior[-48]"),descriptor(meta,"L1_SMA12","quote_price","sum(prior[-12:])/12"),descriptor(meta,"L1_SMA48","quote_price","sum(prior[-48:])/48"),descriptor(meta,"L1_prior_24_interval_direction","state_bool","prior[-1]>prior[-25]"))}
def parse_rows(rows,scope,decision):
 need(type(scope)is dict and canon(scope)==canon(SCOPE) and type(decision)is int and type(rows)is list and len(rows)==48,"SCOPE_OR_LENGTH")
 idx0=rows[0].get("index") if isinstance(rows[0],dict) else None
 need(type(idx0)is int and idx0>=0,"INDEX")
 p=[]
 for i,r in enumerate(rows):
  need(type(r)is dict and set(r)=={"index","close_ms","available_ms","close"},"ROW_FIELDS")
  need(type(r["index"])is int and r["index"]==idx0+i and type(r["close_ms"])is int and r["close_ms"]==(r["index"]+1)*HOUR,"MISSING_OR_GAP")
  need(type(r["available_ms"])is int and r["close_ms"]<r["available_ms"]<decision,"INCOMPLETE_OR_FUTURE")
  need(type(r["close"])is str and 0<len(r["close"])<=40,"PRICE_TYPE")
  try:v=D(r["close"])
  except Exception:raise ValueError("PRICE")
  need(v.is_finite() and 0<v<=1000000000,"PRICE")
  p.append(v)
 need(decision<rows[-1]["close_ms"]+HOUR,"STALE_OR_NEXT_BAR")
 return p
def make_snapshot(rows,scope,decision,meta,original):
 p=parse_rows(rows,scope,decision);ds=catalog(meta)
 with localcontext() as ctx:
  ctx.prec=40
  up,_=original(p,"lagged_state_hold_cash")
  # Same exact Decimal operations used by original L1. Not the daily floating-point R3 variant.
  sma12=sum(p[-12:])/12;sma48=sum(p[-48:])/48
  vals={"L1_prior_47_interval_direction":up,"L1_SMA12":str(sma12),"L1_SMA48":str(sma48),"L1_prior_24_interval_direction":original(p,"momentum_24h")[1]}
  out={"scope":dict(scope),"prior_source_sha256":dig(rows),"prior_first":rows[0]["close_ms"],"prior_last":rows[-1]["close_ms"],"available_ms":max(r["available_ms"] for r in rows),"decision_ms":decision,"features":{k:{"identity":ds[k]["identity"],"unit":ds[k]["unit"],"value":v} for k,v in vals.items()},"valid":True}
 out["identity"]=dig(out);return out
def match(snapshot,rows,scope,decision,meta,original):
 # Recompute expected snapshot/source binding and require exact identity, never trust arbitrary provided scores.
 need(type(snapshot)is dict and canon(snapshot)==canon(make_snapshot(rows,scope,decision,meta,original)),"SNAPSHOT_BINDING")
 p=parse_rows(rows,scope,decision)
 results={k:original(p,k)[1] for k in RULES}
 need(results["lagged_state_hold_cash"]==snapshot["features"]["L1_prior_47_interval_direction"]["value"],"STATE_BIND")
 return {"scope":"SYNTHETIC_STATE_RULE_SIGNAL_ONLY","snapshot_id":snapshot["identity"],"source_blob":meta["state"]["blob"],"rule_signals":results,"eligible_strategy_count":0,"real_orders":0,"native_worker_runs":0,"qualification":"NOT_EVALUATED","execution":"NONE"}
def fixture(k,n=100):
 rng=random.Random(1023);vals=[]
 for i in range(n):
  p=100+i if k=="up" else 200-i if k=="down" else 100 if k=="flat" else 150+((i//9)%2*2-1)*(i%9)+rng.randrange(-9,10)
  vals.append({"index":i,"close_ms":(i+1)*HOUR,"available_ms":(i+1)*HOUR+10,"close":str(p)})
 return vals
def run(sources):
 import copy
 meta,orig=load(sources);counts={};out=[]
 def check(ok,key):
  need(ok,key);counts[key]=counts.get(key,0)+1
 def reject(fn,key):
  try:fn()
  except (ValueError,KeyError,TypeError):check(True,key);return
  check(False,key)
 for name in ("up","down","flat","mixed"):
  rows=fixture(name)
  for t in (48,57,68,79,99):
   prior=rows[t-48:t];decision=prior[-1]["available_ms"]+1;snap=make_snapshot(prior,SCOPE,decision,meta,orig);res=match(snap,prior,SCOPE,decision,meta,orig)
   p=[D(r["close"]) for r in prior]
   with localcontext() as ctx:
    ctx.prec=40
    up=p[-1]>p[0];sma=sum(p[-12:])/D(12)>sum(p)/D(48);mom=p[-1]>p[-25]
    want={"cash":False,"hold":True,"sma_12_48":sma,"momentum_24h":mom,"lagged_state_hold_cash":up,"lagged_state_hold_sma":up or sma}
    check(res["rule_signals"]==want,"independent_exact_rule")
    check(snap["features"]["L1_SMA12"]["value"]==str(sum(p[-12:])/12) and snap["features"]["L1_SMA48"]["value"]==str(sum(p)/48),"sma_decimal_semantics")
   check(snap["available_ms"]<snap["decision_ms"]<prior[-1]["close_ms"]+HOUR,"maturity")
   mutated=copy.deepcopy(rows)
   for r in mutated[t:]:r["close"]="999999"
   same=make_snapshot(mutated[t-48:t],SCOPE,decision,meta,orig)
   check(same==snap,"future_suffix_invariance")
   check(all(v["identity"]==catalog(meta)[k]["identity"] for k,v in snap["features"].items()),"typed_source_identity")
   out.append({"fixture":name,"t":t,"snapshot":snap,"match":res})
 rows=fixture("mixed")[:48];dec=rows[-1]["available_ms"]+1;snap=make_snapshot(rows,SCOPE,dec,meta,orig)
 reject(lambda:make_snapshot(rows[:-1],SCOPE,dec,meta,orig),"short_warmup")
 reject(lambda:make_snapshot(rows,SCOPE,rows[-1]["available_ms"],meta,orig),"same_time_not_yet_known")
 reject(lambda:make_snapshot(rows,SCOPE,rows[-1]["close_ms"],meta,orig),"before_receipt")
 reject(lambda:make_snapshot(rows,SCOPE,rows[-1]["close_ms"]+HOUR,meta,orig),"stale_next_bar")
 reject(lambda:make_snapshot(rows,{**SCOPE,"timeframe_seconds":86400},dec,meta,orig),"wrong_cadence")
 for fld,val in (("index",100),("close_ms",0),("available_ms",dec+1),("close","NaN"),("close","0"),("close",99)):
  tam=copy.deepcopy(rows);tam[4][fld]=val
  reject(lambda:make_snapshot(tam,SCOPE,dec,meta,orig),"bad_bar_"+fld)
 tam=copy.deepcopy(rows);tam[4]["unexpected"]=False;reject(lambda:make_snapshot(tam,SCOPE,dec,meta,orig),"untyped_extra_field")
 tam=copy.deepcopy(snap);tam["features"]["L1_SMA12"]["unit"]="return";reject(lambda:match(tam,rows,SCOPE,dec,meta,orig),"tampered_unit")
 tam=copy.deepcopy(snap);tam["features"]["L1_prior_47_interval_direction"]["value"]=not tam["features"]["L1_prior_47_interval_direction"]["value"];reject(lambda:match(tam,rows,SCOPE,dec,meta,orig),"tampered_value")
 tam=copy.deepcopy(snap);tam["identity"]="0"*64;reject(lambda:match(tam,rows,SCOPE,dec,meta,orig),"tampered_identity")
 tam=copy.deepcopy(snap);tam["features"]["L1_prior_47_interval_direction"]["value"]=int(tam["features"]["L1_prior_47_interval_direction"]["value"]);reject(lambda:match(tam,rows,SCOPE,dec,meta,orig),"bool_int_spoof")
 reject(lambda:make_snapshot(rows,{**SCOPE,"timeframe_seconds":3600.0},dec,meta,orig),"float_int_scope_spoof")
 check(snap["scope"] is not SCOPE and snap["scope"]==SCOPE,"scope_not_alias")
 tam=dict(sources);tam["state"]+="\n";reject(lambda:load(tam),"tampered_pin")
 return {"source":meta,"scope":"SYNTHETIC_FIXED_L1_SOURCE_ONLY","descriptors":catalog(meta),"controls":counts,"control_total":sum(counts.values()),"snapshots":out,"source_limits":{"L1":"exact selected pure assignments only; no historical or economic run; original next-open proxy not established as executable after close receipt","R3_bank":"fixed daily floating-point bank not reused as hourly Decimal source; same typed provenance/closed snapshot shape with distinct identity","match_fixture":"HOLD_FIXED_LITERAL_INPUT_ONLY","registry":"SOURCE_REVIEW_ONLY_NO_DB_OR_RUNTIME_WRITE","EBR05":"HOLD_MONTHLY_LAGGED_RETURN_CONTRACT_NOT_L1_CLOSES","market_worker_deployment":"NOT_RUN","probability_prediction":"NOT_IMPLEMENTED"}}
