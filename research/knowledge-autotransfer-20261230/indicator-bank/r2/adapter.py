"""DF-FR synthetic bounded indicator bank candidate; no exchange, no arbitrary eval, no file I/O."""
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from datetime import date,timedelta
from decimal import Decimal as D
from fractions import Fraction
import ast,hashlib,json,random,math,importlib.metadata as md

REF="e4b2b5b3512ae13e6630db03db212f9abdb5c875"
PINS={
 "ast":("research/df-fr-r31-e01-20261226/bounded_ast.py","cf731a1518bec7b00236562b2bbc4bb14fb03f0e",("need","canonical","digest","sha","evaluate")),
 "daily":("research/stage-b-shadow-20261229/mature-daily-prototypes/daily_signal.py","82d40d97aebe82604342f9c6fdc077ad24d80047",("need","signal")),
 "rsi":("research/fkd-20261229/practitioner-r2-reference/r2-r2.py","602042962fc9745f3aa2606c70675baf51335856",("rsi","indicators")),
 "economic":("research/ebr-r-20261228/faber-industry10-rotation/worker-transfer-2020-24/pre-score/src/df_fr_runtime/faber_kernel.py","b814a8eb4b3d44dd3f12fc86e7d1fbf591141140",("step",))}
TA_REF='a890410710a6e483c9ba08da7f3dd5089e4b9dff'
TA={
 "utils":("9f93bab0c7a39abe12e7e3d2ea1d92de5d5849bf",("IndicatorMixin","_ema","_sma")),
 "trend":("553afad82eb2f3456d6601f29b7033a7cad53e89",("SMAIndicator","EMAIndicator","MACD")),
 "momentum":("69a4cda7b478459f0eda8370ba398e04d73e1110",("RSIIndicator","ROCIndicator")),
 "volatility":("3bbf57e1e6cfde105f2c159e29c0e1819c149d9c",("AverageTrueRange","BollingerBands","DonchianChannel")),
 "volume":("eabf4d253ca49555fbeaa480fa9345474c9edb41",("VolumeWeightedAveragePrice","OnBalanceVolumeIndicator","MFIIndicator"))}
TA_LICENSE="96fbf93fe23a71129c9b78befb8364ce125b3093"
DESCRIPTOR_SHA="01f9beb66b704df9dd11f27ba13581be4d85367d5111f41534a3c001d93cad81"
LIBS={"numpy":"2.3.5","pandas":"2.2.3"}
DAY=86400000
GRAMMAR="SYNTH_CLOSED_BANK_R1_BOUNDED_UNIT_V1"
ROLE="SYNTHETIC_SPOT_BASE_QUANTITY_DAILY_ONLY"
def need(x,msg):
 if not x: raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def gb(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def load(sources):
 need(set(sources)==set(PINS)|{"ta_"+k for k in TA}|{"ta_license"},"SOURCE_SET")
 env={};pins={}
 for k,(p,h,names) in PINS.items():
  raw=sources[k].encode();need(gb(raw)==h,"SOURCE_BLOB")
  tree=ast.parse(sources[k]);nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names]
  if k=="ast":
   nodes.extend(x for x in tree.body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id=="PRIM")
  need(set(x.name for x in nodes if isinstance(x,ast.FunctionDef))==set(names),"SOURCE_FUNCTIONS")
  ctx={"D":D,"Decimal":D,"hashlib":hashlib,"json":json}
  exec(compile(ast.Module(body=nodes,type_ignores=[]),p,"exec"),ctx)
  env[k]=ctx;pins[k]={"path":p,"ref":REF,"blob":h,"sha256":hashlib.sha256(raw).hexdigest()}
 ctx={"np":np,"pd":pd,"math":math}
 for k,(h,names) in TA.items():
  raw=sources["ta_"+k].encode();need(gb(raw)==h,"TA_BLOB")
  tree=ast.parse(sources["ta_"+k]);nodes=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names]
  need({x.name for x in nodes}==set(names),"TA_DEFINITIONS")
  exec(compile(ast.Module(body=nodes,type_ignores=[]),"ta/"+k+".py","exec"),ctx)
  pins["ta_"+k]={"repository":"bukosabino/ta","ref":TA_REF,"path":"ta/"+k+".py","blob":h,"sha256":hashlib.sha256(raw).hexdigest(),"scope":"exact selected pure definitions, not package installed"}
 need(gb(sources["ta_license"].encode())==TA_LICENSE,"TA_LICENSE")
 env["ta"]=ctx
 pins["ta_license"]={"repository":"bukosabino/ta","ref":TA_REF,"path":"LICENSE","blob":TA_LICENSE}
 return env,pins
def source_descriptors(raw):
 need(type(raw)is str and hashlib.sha256(raw.encode()).hexdigest()==DESCRIPTOR_SHA,"DESCRIPTOR_BYTES")
 d=json.loads(raw);need(d["schema_version"]==1 and len(d["components"])==16,"DESCRIPTOR_SCHEMA")
 out={}
 for c in d["components"]:
  need(c["id"] not in out and c["kind"]=="indicator" and c["status"]=="hold","DESCRIPTOR_ID_STATUS")
  for p in c["provenance"]:
   path=p["path"];need(p["repository"]=="bukosabino/ta" and p["ref"]==TA_REF and path in {"ta/"+k+".py" for k in TA},"PROVIDER_PATH")
   k=path.split("/")[-1][:-3];need(p["blob"]==TA[k][0],"PROVIDER_BLOB")
  need(all(v["timeframe_seconds"] is None and v["available_at"]=="closed" for v in c["inputs"]+c["outputs"]),"BAR_RELATIVE")
  out[c["id"]]=c
 return out
def catalog(pins,descriptors):
 bind={
 "sma_rel":("ta011_sma",{"window":"p"},["sma"]),
 "ema_rel":("ta011_ema_first_close_seed",{"window":"p"},["ema"]),
 "roc":("ta011_roc_percent",{"window":"p"},["roc"]),
 "rolling_vwap_rel":("ta011_rolling_typical_price_vwap_proxy",{"window":"p"},["rolling_vwap_proxy"]),
 "ta_rsi14":("ta011_rsi_ewm_flat100",{"window":14},["rsi"]),
 "ta_macd_rel":("ta011_macd_ewm",{"window_fast":12,"window_slow":26,"window_sign":9},["macd"]),
 "ta_atr_rel":("ta011_atr_firstbar_range",{"window":14},["atr"]),
 "ta_bollinger_width":("ta011_bollinger_ddof0",{"window":20,"window_dev":2},["bandwidth"]),
 "ta_donchian_prior_width":("ta011_donchian_prior_channel",{"window":20,"offset":1},["upper_prior","lower_prior"]),
 "ta_obv":("ta011_obv_tie_positive",{},["obv"]),
 "ta_mfi14":("ta011_mfi_typical_signed_flow",{"window":14},["mfi"])}

 entries={}
 def add(family,name,p,unit,w,fields,library,definition):
  ident=f"{name}.{p}" if p is not None else name
  spec={"id":ident,"family":family,"kind":"indicator","version":"synthetic.1","type":"n","unit":unit,
    "timeframe_seconds":86400,"available_at":"closed_frame_after_release","product":ROLE,"warmup_frames":w,
    "parameters":{} if p is None else {"window":{"instance":p,"allowed":[5,10,20],"mutable_by_instance_rebind":True}},
    "input_fields":fields,"source":library,"definition":definition,"missing":"reject incomplete or gap; warmup None",
    "batch":True,"incremental":"NOT_VERIFIED","scope":"REFERENCE_COMPUTE_ONLY"}
  if name in bind:
   key,par,outputs=bind[name];c=descriptors[key]
   fixed={k:p if v=="p" else v for k,v in par.items()}
   need(set(fixed)==set(c["parameters"]),"PARAMETER_FIELDS")
   need(all(c["parameters"][k]["min"]<=v<=c["parameters"][k]["max"] for k,v in fixed.items()),"PARAMETER_RANGE")
   need(set(outputs)<={v["name"] for v in c["outputs"]},"OUTPUT_BIND")
   spec["upstream_descriptor"]={"id":key,"identity":dig(c),"fixed_parameters":fixed,"raw_outputs":outputs,"real_status":"HOLD","bar_axis":"equal_duration_closed_bars"}
  spec["identity"]=dig(spec);entries[ident]=spec
 for w in [5,10,20]:
  add("trend","sma_rel",w,"dimensionless_return",w,["close"],pins["ta_trend"],"close / ta.SMAIndicator trailing SMA - 1")
  add("trend","ema_rel",w,"dimensionless_return",w,["close"],pins["ta_trend"],"close / ta.EMAIndicator(span=w,adjust=False,min_periods=w) - 1; seed first input")
  add("momentum","roc",w,"dimensionless_return",w+1,["close"],pins["ta_momentum"],"ta.ROCIndicator percent divided by 100")
  add("volatility","hist_vol",w,"dimensionless_return",w+1,["close"],LIBS,"population standard deviation of w prior simple returns incl current; no annualization")
  add("volume","rolling_vwap_rel",w,"dimensionless_return",w,["high","low","close","base_qty"],pins["ta_volume"],"close / ta.VolumeWeightedAveragePrice -1; rolling not session VWAP; denom=0 -> None")
 add("momentum","rsi2",None,"rsi_0_100",3,["close"],pins["rsi"],"fixed original recursive two-change gain/loss RSI, flat=50")
 add("trend","tv_supertrend10_3",None,"state_0_1",10,["open","high","low","close"],pins["daily"],"fixed original TV-reference state (not vendor exact)")
 add("structure","donchian20_state",None,"state_0_1",21,["high","low","close"],pins["daily"],"prior 20 completed high/low strict breakout state")
 add("momentum","ta_rsi14",None,"rsi_0_100",15,["close"],pins["ta_momentum"],"RSIIndicator fixed14 alpha=1/14 first delta replaced0; own seed differs from R2, full14 changes enforced")
 add("trend","ta_macd_rel",None,"dimensionless_return",26,["close"],pins["ta_trend"],"MACD line 12,26 divided by current close, signal line not used")
 add("volatility","ta_atr_rel",None,"dimensionless_return",14,["open","high","low","close"],pins["ta_volatility"],"ATR14 / close; library zero warmup masked")
 add("volatility","ta_bollinger_width",None,"dimensionless_return",20,["close"],pins["ta_volatility"],"20-window 2sigma width(percent) /100")
 add("structure","ta_donchian_prior_width",None,"dimensionless_return",21,["high","low","close"],pins["ta_volatility"],"prior Donchian offset1 upper-lower divided by current close; not breakout rule")
 add("volume","ta_obv",None,"base_qty",1,["close","base_qty"],pins["ta_volume"],"OBV seeded first volume; equal close volume addition in ta implementation")
 add("volume","ta_mfi14",None,"index_0_100",15,["high","low","close","base_qty"],pins["ta_volume"],"MFI14 full 14 changes mask; fillna false")
 return entries
def hold_registry():
 return {"ta_lib_external":"HOLD_NOT_INSTALLED","pandas_ta_classic":"HOLD_NOT_INSTALLED","ta":"HOLD_NOT_INSTALLED","deap":"HOLD_NOT_INSTALLED",
  "microstructure":"HOLD_NO_TRADES_OR_DEPTH","derivatives":"HOLD_NO_FUNDING_OI_CONTRACT_METADATA","options":"HOLD_NO_OPTION_QUOTES_CONTRACTS_IV_MODEL","cross_asset":"HOLD_NO_ALIGNED_PRODUCT_PANEL","session_vwap":"HOLD_NO_SESSION_ANCHOR","fundamental":"HOLD_NO_PIT_PUBLICATION"}
def validate_rows(rows):
 need(type(rows)is list and 26<=len(rows)<=1000,"FRAME_COUNT")
 for i,r in enumerate(rows):
  need(type(r)is dict and set(r)=={"index","close_ms","available_ms","open","high","low","close","base_qty"},"FRAME_FIELDS")
  need(type(r["index"])is int and r["index"]==i and type(r["close_ms"])is int and r["close_ms"]==(i+1)*DAY and type(r["available_ms"])is int and r["available_ms"]==r["close_ms"]+10,"FRAME_CLOCK_GAP")
  need(all(type(r[k]) in (int,float) and math.isfinite(r[k]) for k in ("open","high","low","close","base_qty")),"INVALID_INPUT_OR_MISSING")
  need(0<r["low"]<=min(r["open"],r["close"])<=max(r["open"],r["close"])<=r["high"] and r["base_qty"]>=0,"OHLCV")
def bank(rows,env,entries):
 validate_rows(rows)
 c=np.asarray([r["close"] for r in rows],dtype=float)
 h=np.asarray([r["high"] for r in rows],dtype=float);l=np.asarray([r["low"] for r in rows],dtype=float);v=np.asarray([r["base_qty"] for r in rows],dtype=float)
 tc=env["ta"];cs=pd.Series(c);hs=pd.Series(h);ls=pd.Series(l);vs=pd.Series(v)
 result={}
 def vals(a,pre,mask=None):
  return [None]*pre+[None if (not np.isfinite(x) or mask is not None and not mask[i]) else float(x) for i,x in enumerate(a)]
 for w in (5,10,20):
  avg=tc["SMAIndicator"](cs,w,False).sma_indicator().to_numpy()[w-1:]
  result[f"sma_rel.{w}"]=vals(c[w-1:]/avg-1,w-1)
  ema=tc["EMAIndicator"](cs,w,False).ema_indicator().to_numpy()
  result[f"ema_rel.{w}"]=vals(c[w-1:]/ema[w-1:]-1,w-1)
  ret=c[1:]/c[:-1]-1
  result[f"roc.{w}"]=vals(tc["ROCIndicator"](cs,w,False).roc().to_numpy()[w:]/100,w)
  result[f"hist_vol.{w}"]=vals(sliding_window_view(ret,w).std(axis=1,ddof=0),w)
  vol=sliding_window_view(v,w).sum(axis=1);vwap=tc["VolumeWeightedAveragePrice"](hs,ls,cs,vs,w,False).volume_weighted_average_price().to_numpy()[w-1:]
  value=np.full_like(vol,np.nan);np.divide(c[w-1:],vwap,out=value,where=(vol>0)&(vwap>0))
  result[f"rolling_vwap_rel.{w}"]=vals(value-1,w-1)
 d0=date(2000,1,1);rs=env["rsi"]["indicators"]({d0+timedelta(days=i):D(str(x)) for i,x in enumerate(c)})
 result["rsi2"]=[None if i<2 else float(rs[d0+timedelta(days=i)][0]) for i in range(len(c))]
 orig=env["daily"]["signal"]([tuple(Fraction(str(r[k])) for k in ("open","high","low","close")) for r in rows])
 result["tv_supertrend10_3"]=[None if x[0] is None else float(x[0]) for x in orig]
 result["donchian20_state"]=[None if x[2] is None else float(x[2]) for x in orig]
 result["ta_rsi14"]=vals(tc["RSIIndicator"](cs,14,False).rsi().to_numpy()[14:],14)
 result["ta_macd_rel"]=vals(tc["MACD"](cs,26,12,9,False).macd().to_numpy()[25:]/c[25:],25)
 result["ta_atr_rel"]=vals(tc["AverageTrueRange"](hs,ls,cs,14,False).average_true_range().to_numpy()[13:]/c[13:],13)
 result["ta_bollinger_width"]=vals(tc["BollingerBands"](cs,20,2,False).bollinger_wband().to_numpy()[19:]/100,19)
 dc=tc["DonchianChannel"](hs,ls,cs,20,1,False)
 result["ta_donchian_prior_width"]=vals((dc.donchian_channel_hband()-dc.donchian_channel_lband()).to_numpy()[20:]/c[20:],20)
 result["ta_obv"]=vals(tc["OnBalanceVolumeIndicator"](cs,vs,False).on_balance_volume().to_numpy(),0)
 result["ta_mfi14"]=vals(tc["MFIIndicator"](hs,ls,cs,vs,14,False).money_flow_index().to_numpy()[14:],14)
 need(set(result)==set(entries) and all(len(x)==len(rows) for x in result.values()),"BANK_SCHEMA")
 return result
def validate_expression(x,entries,primitives,depth=0):
 need(type(x)is list and x and depth<=4,"AST_DEPTH")
 if x[0]=="term":
  need(len(x)==3,"TERM")
  if x[1]=="b":
   need(type(x[2]) is bool,"BOOL");return "b",None,1,set()
  need(x[1]=="n" and type(x[2]) is str and x[2] in entries,"UNKNOWN_TERMINAL")
  return "n",entries[x[2]]["unit"],1,{x[2]}
 need(type(x[0])is str and x[0] in primitives,"UNSUPPORTED_NODE")
 ret,types=primitives[x[0]]
 need(len(x)==len(types)+1,"ARITY")
 children=[validate_expression(v,entries,primitives,depth+1) for v in x[1:]]
 need([v[0] for v in children]==types,"TYPE")
 units={v[1] for v in children if v[0]=="n"};need(len(units)<=1,"UNIT_MISMATCH")
 count=1+sum(v[2] for v in children);need(count<=31,"SIZE")
 return ret,(next(iter(units)) if ret=="n" else None),count,set().union(*(v[3] for v in children))
def identity(ast0,entries,primitives):
 typ,unit,n,keys=validate_expression(ast0,entries,primitives);return dig({"grammar":GRAMMAR,"role":ROLE,"cadence":DAY,"ast":ast0,"descriptors":[entries[k]["identity"] for k in sorted(keys)]})
def eval_series(ast0,bank0,entries,env):
 t,u,n,keys=validate_expression(ast0,entries,env["ast"]["PRIM"])
 return [None if any(bank0[k][i] is None for k in keys) else env["ast"]["evaluate"](ast0,{k:D(str(bank0[k][i])) for k in keys}) for i in range(len(next(iter(bank0.values()))))]
def term(n):return ["term","n",n]
def candidate(rng,entries):
 groups={}
 for k,v in entries.items():groups.setdefault(v["unit"],[]).append(k)
 a,b=rng.sample(groups["dimensionless_return"],2)
 c,d=rng.sample(groups["dimensionless_return"],2)
 # Numeric data expression itself is a newly generated indicator plus another comparative filter.
 num=[rng.choice(["add","sub"]),term(a),term(b)]
 pred=[rng.choice(["gt","lt"]),num,term(c)]
 st=[rng.choice(["gt","lt"]),term("tv_supertrend10_3"),term("donchian20_state")]
 alt=[rng.choice(["gt","lt"]),term(c),term(d)]
 return [rng.choice(["and","or"]),pred,rng.choice([st,alt])]
def mutate(parent,rng,entries):
 x=json.loads(json.dumps(parent));numeric=[]
 def walk(z):
  if z[0]=="term" and z[1]=="n" and "." in z[2]:numeric.append(z)
  elif z[0]!="term":
   for v in z[1:]:walk(v)
 walk(x)
 need(numeric,"NO_MUTABLE_TERM")
 node=rng.choice(numeric);family=node[2].rsplit(".",1)[0]
 options=[k for k in entries if k.startswith(family+".") and k!=node[2]]
 node[2]=rng.choice(options)
 # Bounded type-preserving structure mutation in addition to a genuine period change.
 if rng.random()<.75:
  other=candidate(rng,entries)
  slot=rng.choice([1,2]);x[slot]=other[slot]
 return x
def fixture(seed,n=115):
 rr=random.Random(seed);rows=[];c=100.
 for i in range(n):
  o=c;dr=(.4 if (i//12)%2==0 else -.32)+rr.uniform(-1.05,1.05)
  c=o+dr;h=max(o,c)+rr.uniform(.1,1.15);l=min(o,c)-rr.uniform(.1,1.15)
  rows.append({"index":i,"close_ms":(i+1)*DAY,"available_ms":(i+1)*DAY+10,"open":o,"high":h,"low":l,"close":c,"base_qty":50+(i*13)%30+rr.uniform(0,20)})
 return rows
def economics(rows,signals,span,step):
 wprev=[0.,1.];wealth=1.;events=[]
 for i in span:
  s=signals[i];need(type(s)is bool,"MISSING_SIGNAL_AT_DECISION")
  decision=rows[i]["available_ms"]+1
  need(rows[i]["close_ms"]<decision<rows[i+1]["close_ms"]<rows[i+2]["close_ms"],"MATURE_CLOCK")
  target=[float(s),float(not s)]
  movement=rows[i+2]["close"]/rows[i+1]["close"]-1
  net,turn,wprev=step(target,wprev,[movement,0],.0025,first=False)
  need(math.isfinite(net) and net>-1,"ECONOMICS")
  wealth*=1+net
  events.append({"signal":i,"decision_ms":decision,"reference_close":i+1,"outcome_close":i+2,"position":s,"net":net,"turnover":turn})
 final,turn,_=step([0.,1.],wprev,[0.,0.],.0025,first=False)
 return {"wealth":wealth*(1+final),"terminal_exit_turnover":turn,"terminal_exit_net":final,"steps":len(events),"events":events}
def run(sources,descriptor_raw):
 need(all(md.version(p)==v for p,v in LIBS.items()),"LIB_VERSION")
 env,pins=load(sources);descriptors=source_descriptors(descriptor_raw);entries=catalog(pins,descriptors);allresults=[]
 for seed in (1001,1002):
  rows=fixture(seed);dev=rows[:68];devbank=bank(dev,env,entries);devspan=list(range(25,66));obsspan=list(range(70,112))
  rng=random.Random(seed+10);parents=[];seen=set();attempts=[]
  for k in range(32):
   x=candidate(rng,entries);cid=identity(x,entries,env["ast"]["PRIM"]);s=eval_series(x,devbank,entries,env);p=tuple(s[i] for i in devspan)
   eligible=None not in p and p not in seen
   if eligible:seen.add(p);parents.append((x,cid,s))
   attempts.append([cid,eligible])
   if len(parents)==4:break
  need(len(parents)==4,"PARENT_BEHAVIOR_BUDGET_HOLD")
  parentstats=[economics(dev,s,devspan,env["economic"]["step"]) for x,cid,s in parents]
  winner=max(range(4),key=lambda i:(parentstats[i]["wealth"],-i));blind=random.Random(seed+321).randrange(4)
  children=[]
  for label,pidx in (("feedback",winner),("random",blind)):
   rr=random.Random(seed+44);proposals=[]
   for k in range(32):
    x=mutate(parents[pidx][0],rr,entries);cid=identity(x,entries,env["ast"]["PRIM"]);s=eval_series(x,devbank,entries,env);p=tuple(s[i] for i in devspan)
    valid=p not in seen and None not in p
    proposals.append([cid,valid])
    if valid:break
   need(valid,"CHILD_BEHAVIOR_BUDGET_HOLD")
   children.append({"arm":label,"parent":parents[pidx][1],"ast":x,"id":cid,"attempts":proposals})
  lock={"seed":seed,"parent_ids":[p[1] for p in parents],"parent_feedback":[p["wealth"] for p in parentstats],"feedback_mature_ms":dev[-1]["available_ms"],"children":children}
  lock["lock_sha"]=dig(lock)
  # Full evaluation only after both choices are locked; independent causal prefix control.
  fullbank=bank(rows,env,entries);need(all(fullbank[k][:len(dev)]==devbank[k] for k in entries),"FUTURE_PREFIX")
  out=[]
  for p in parents:
   out.append({"id":p[1],"ast":p[0],"metrics":economics(rows,eval_series(p[0],fullbank,entries,env),obsspan,env["economic"]["step"])})
  for child in children:
   out.append({"id":child["id"],"ast":child["ast"],"metrics":economics(rows,eval_series(child["ast"],fullbank,entries,env),obsspan,env["economic"]["step"])})
  uniq=[len(set(tuple(row["position"] for row in q["metrics"]["events"]) for q in out[:4]+[out[k]])) for k in (4,5)]
  generated={}
  def visit(node):
   if node[0]=="term":return
   typ,unit,count,used=validate_expression(node,entries,env["ast"]["PRIM"])
   if typ=="n":
    cid=identity(node,entries,env["ast"]["PRIM"])
    arr=eval_series(node,fullbank,entries,env)
    generated[cid]={"expression":node,"unit":unit,"features":sorted(used),"valid":sum(v is not None for v in arr),"series_digest":dig([None if v is None else str(v) for v in arr])}
   for x in node[1:]:visit(x)
  for q in out:visit(q["ast"])
  consumed=set().union(*(validate_expression(q["ast"],entries,env["ast"]["PRIM"])[3] for q in out))
  # Compare budgets explicitly; unequal OBS behavior uniqueness means no fair economic inference.
  allresults.append({"seed":seed,"parent_attempts":attempts,"lock":lock,"parent_dev":parentstats,"obs":out,"obs_unique_behaviors_by_arm":uniq,"equal_unique_OBS":uniq[0]==uniq[1],"dev_unique_per_arm":5,"computed_generated_numeric_indicators":generated,"consumed_feature_instances":sorted(consumed),"consumed_families":sorted({entries[k]["family"] for k in consumed}),"economic_claim":"NONE"})
 return {"scope":ROLE,"library_versions":LIBS,"sources":pins,"descriptor_source_sha256":DESCRIPTOR_SHA,"descriptors":entries,"unbound_ta_descriptors":sorted(set(descriptors)-{r["upstream_descriptor"]["id"] for r in entries.values() if "upstream_descriptor" in r}),"hold":hold_registry(),"counts":{"active_feature_parameter_instances":len(entries),"families":len(set(v["family"] for v in entries.values())),"upstream_ta_descriptors_bound":len({r["upstream_descriptor"]["id"] for r in entries.values() if "upstream_descriptor" in r}),"market_consumers":0,"native_worker_runs":0},"synthetic_scenes":allresults,"qualification":"NOT_EVALUATED"}
