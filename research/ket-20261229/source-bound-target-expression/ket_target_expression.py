"""KET target-only historical expression: bounded canonical research serialization.
No new Worker family, arbitrary evaluation, financial scoring or authority.
Original pinned portfolio_target remains unchanged.
"""
import argparse,copy,hashlib,json,os,re,time
from pathlib import Path
from fractions import Fraction as Q
from df_fr_runtime import contract as C,portfolio_target as P,faber_fixed as F,faber_compute as FC,faber_kernel as K,ura_reference as U,task_store as T
from df_fr_runtime import __version__
SCHEMA="df-fr/source-bound-monthly-portfolio-targets/v0.1"
SCOPE="EXPOSED_HISTORICAL_TARGET_ONLY_RESEARCH"
SOURCE="1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"
PANEL="7fa562c804a89a16663177f9e65c65b236012535e5d9f127fedb94a3b9d60ab2"
KET03="d82b6602c4e13ebc1391c17151b214d4a0568d79959eaa7ab049d97181c9c7e3"
MANIFEST="4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab"
CATALOG="caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842"
ORIGINAL_SYNTH="bc706589661bd1ad137922499def9b2c947bf120bb63af905b1685a906cf6e4d"
RULES={
"strict":("URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1","4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70","COMBO_TOP3"),
"hold5":("URA-EBR-R-FABER-INDUSTRY10-HOLD5-20261228-1","fa41338b081001d073ced9f26c3f21aac8699087838dc32fe831376d68f896eb","COMBO_TOP3_HOLD5"),
"equal":("URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1","4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70","EQUAL10_COMPARATOR")}
def need(x,r):
 if not x:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def readpin(p,h):
 need(p.is_file() and not p.is_symlink(),"PATH");b=p.read_bytes();need(sha(b)==h,"PIN");return b
def save(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"READBACK");return sha(b)
def rat(x):return f"{x.numerator}/{x.denominator}"
def hex64(x):return type(x) is str and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def prevmonth(x):
 need(type(x) is int and 1<=x%100<=12 and 1900<=x//100<=2100,"MONTH")
 return x-1 if x%100>1 else x-89
def validate_body(b):
 # Canonical exact rational weights, explicit residual cash role and separate
 # lagged observation vs UNKNOWN availability. No actual usable-time assertion.
 need(type(b) is dict and set(b)=={"schema","scope","source","mechanism","calendar","units","risk_sleeves","cash_sleeve","rows","decision_eligible","real_execution_authorized"},"FIELDS")
 need(b["schema"]==SCHEMA and b["scope"]==SCOPE and b["decision_eligible"] is False and b["real_execution_authorized"] is False,"SCOPE")
 source=b["source"];need(type(source) is dict and set(source)=={"source_sha256","panel_sha256","source_kind","historical_vintage_availability"} and hex64(source["source_sha256"]) and hex64(source["panel_sha256"]) and source["source_kind"]=="EXPOSED_HISTORICAL_REFERENCE_TOTAL_RETURN" and source["historical_vintage_availability"]=="UNKNOWN","SOURCE")
 m=b["mechanism"];need(type(m) is dict and set(m)=={"asset_id","asset_content_hash","policy_id","implementation_sha256","protocol_sha256"} and type(m["asset_id"]) is str and re.fullmatch(r"[A-Z0-9_-]{1,128}",m["asset_id"]) is not None and type(m["policy_id"]) is str and re.fullmatch(r"[A-Z0-9_-]{1,96}",m["policy_id"]) is not None and all(hex64(m[k]) for k in ("asset_content_hash","implementation_sha256","protocol_sha256")),"MECHANISM")
 need(b["calendar"]=="MONTHLY_PRECEDING_OBSERVATION_LABEL_NOT_AVAILABLE_AT" and b["units"]=={"weights":"EXACT_RATIONAL_FRACTION_OF_TOTAL_RESEARCH_CAPITAL","input_returns":"MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL","cash_role":"RESIDUAL_TARGET_ONLY_NO_RETURN_ASSUMPTION"},"UNITS")
 sl=b["risk_sleeves"];need(type(sl) is list and 1<=len(sl)<=16 and len(set(sl))==len(sl) and all(type(x) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",x) for x in sl),"SLEEVES")
 need(b["cash_sleeve"]=="RESIDUAL_CASH_TARGET" and b["cash_sleeve"] not in sl,"CASH_ROLE")
 rows=b["rows"];need(type(rows) is list and 1<=len(rows)<=240,"ROW_COUNT")
 last=None
 for row in rows:
  need(type(row) is dict and set(row)=={"effective_month","last_observation_month","available_at","risk_weights","cash_weight"},"ROW_FIELDS")
  d=row["effective_month"];prior=prevmonth(d)
  need(row["last_observation_month"]==prior and row["available_at"] is None and (last is None or last==prior),"CLOCK")
  w=row["risk_weights"];need(type(w) is list and len(w)==len(sl),"DIMENSION")
  vals=[P.q(v) for v in w];cash=P.q(row["cash_weight"]);need(sum(vals)+cash==1,"SIMPLEX");last=d
 return b
def encode(b):
 validate_body(b);h=C.digest(b);raw=C.canonical({"body":b,"target_expression_sha256":h});need(len(raw)<=C.LIMIT_BYTES,"SIZE_LIMIT");return raw
def decode(raw):
 need(type(raw) is bytes and len(raw)<=C.LIMIT_BYTES,"SIZE_LIMIT")
 x=U._decode(raw);need(type(x) is dict and set(x)=={"body","target_expression_sha256"} and encode(x["body"])==raw,"CANONICAL_OR_IDENTITY")
 return x
def mechanism(ref,k):
 aid,h,policy=RULES[k];r=U.lookup(ref,aid,MANIFEST,CATALOG);x=r["asset"]
 need(x["asset_id"]==aid and x["content_hash"]==h and x["reuse_scope"]==["research"] and x["real_execution_authorized"] is False,"URA_SOURCE")
 return {"asset_id":aid,"asset_content_hash":h,"policy_id":policy,"implementation_sha256":F.KERNEL_SHA,"protocol_sha256":F.PROTOCOL_SHA}
def newbody(k,ref):
 return {"schema":SCHEMA,"scope":SCOPE,"source":{"source_sha256":SOURCE,"panel_sha256":PANEL,"source_kind":"EXPOSED_HISTORICAL_REFERENCE_TOTAL_RETURN","historical_vintage_availability":"UNKNOWN"},"mechanism":mechanism(ref,k),"calendar":"MONTHLY_PRECEDING_OBSERVATION_LABEL_NOT_AVAILABLE_AT","units":{"weights":"EXACT_RATIONAL_FRACTION_OF_TOTAL_RESEARCH_CAPITAL","input_returns":"MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL","cash_role":"RESIDUAL_TARGET_ONLY_NO_RETURN_ASSUMPTION"},"risk_sleeves":list(FC.NAMES),"cash_sleeve":"RESIDUAL_CASH_TARGET","rows":[],"decision_eligible":False,"real_execution_authorized":False}
def refusal(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):return True
 return False
def main(a):
 start=time.monotonic();os.umask(0o077);out=a.output;out.mkdir(mode=0o700,exist_ok=False);checks=[]
 def ck(k,v):need(v,k);checks.append(k)
 prior=json.loads(readpin(a.ket03_receipt,KET03));ck("PRIOR_EXACT_SOURCE_PANEL",prior["source_sha256"]==SOURCE and prior["panel_sha256"]==PANEL)
 panel=json.loads(readpin(a.panel,PANEL));ck("PINNED_PANEL",FC.validate_panel(panel)==PANEL and panel["source_sha256"]==SOURCE)
 F.verify_artifacts();P.pin()
 old=readpin(a.old_synthetic,ORIGINAL_SYNTH);ck("OLD_SYNTHETIC_STILL_PARSES",C.parse(old).spec_sha256==ORIGINAL_SYNTH)
 # Compiler uses prior observed rows only. Current key is a sentinel, no value.
 # Any accidental economic evaluation raises, even if later code changes.
 def forbidden(*args,**kwargs):raise AssertionError("NO_ECONOMIC_SCORING")
 K.step=forbidden;FC.compute=forbidden
 bodies={k:newbody(k,a.reference) for k in RULES}
 ticks=panel["ticks"];dates=panel["dates"];state=set();oracle_state=set();check_count=0
 for i,t in enumerate(dates[12:],12):
  prefix={d:[z/10000 for z in r] for d,r in zip(dates[:i],ticks[:i])};prefix[t]=None
  sc=K.scores(prefix,t,"combo");rank=sorted(range(10),key=lambda j:(-sc[j],j))
  strict={j for j,v in enumerate(K.weights(sc,3)) if v>0};state=K.policy(rank,state)
  # Independent exact rational ranking diagnostic; original implementation
  # remains float. Any exact rank/selection discrepancy is not retuned.
  def score(j):
   z=[]
   for n in (1,3,6,9,12):
    w=Q(1)
    for r in ticks[i-n:i]:w*=1+Q(r[j],10000)
    z.append(w-1)
   return sum(z)/5
  er=sorted(range(10),key=lambda j:(-score(j),j))
  need(rank==er and strict==set(er[:3]),"STRICT_ORACLE")
  keep=oracle_state.intersection(er[:5]);take=list(er)
  for j in take:
   if len(keep)==3:break
   keep.add(j)
  oracle_state=keep;need(state==oracle_state,"HOLD5_ORACLE")
  cksets={"strict":strict,"hold5":state,"equal":set(range(10))}
  for key,selected in cksets.items():
   size=10 if key=="equal" else 3;need(len(selected)==size,"SELECTION_SIZE")
   # Membership is observed from original float rule; exact 1/k is the
   # declared equal-weight allocation, not claimed exact momentum precision.
   weights=[Q(1,size) if j in selected else Q(0) for j in range(10)]
   need(sum(weights)==1,"WEIGHT_SUM")
   row={"effective_month":t,"last_observation_month":dates[i-1],"available_at":None,"risk_weights":list(map(rat,weights)),"cash_weight":"0/1"}
   bodies[key]["rows"].append(row);check_count+=1
 ck("INDEPENDENT_RANK_AND_HOLD5_ALL60",check_count==180)
 ck("PAST_ONLY_SENTINEL_ALL60",check_count==180)
 public={};raws={}
 for key,b in bodies.items():
  raw=encode(b);item=decode(raw);need(item["body"]==b,"READBACK_ID")
  fn=out/(key+"-targets-private.json");pin=save(fn,raw);need(decode(fn.read_bytes())==item,"REOPEN")
  public[key]={"target_expression_sha256":item["target_expression_sha256"],"private_file_sha256":pin,"private_bytes":len(raw),"months":len(b["rows"]),"risk_sleeves":len(b["risk_sleeves"]),"mechanism":b["mechanism"]}
  raws[key]=raw
 ck("THREE_DISTINCT_CANONICAL_TARGET_IDENTITIES",len({v["target_expression_sha256"] for v in public.values()})==3)
 ck("FULL_POLICY_FIXED_60_MONTHS",all(x["months"]==60 and x["risk_sleeves"]==10 for x in public.values()))
 ck("NO_RETURNS_IN_TARGET_ROWS",all(set(r)=={"effective_month","last_observation_month","available_at","risk_weights","cash_weight"} for b in bodies.values() for r in b["rows"]))
 b=copy.deepcopy(bodies["strict"]);b["rows"][0]["available_at"]="2020-01-01";ck("UNPROVED_AVAILABILITY_REFUSED",refusal(lambda:encode(b)))
 b=copy.deepcopy(bodies["strict"]);b["rows"][0]["last_observation_month"]=b["rows"][0]["effective_month"];ck("LOOKAHEAD_CLOCK_REFUSED",refusal(lambda:encode(b)))
 b=copy.deepcopy(bodies["strict"]);b["rows"][0]["cash_weight"]="1/2";ck("CASH_SUM_REFUSED",refusal(lambda:encode(b)))
 b=copy.deepcopy(bodies["strict"]);b["rows"][0]["returns"]=[0]*10;ck("RETURN_FIELD_REFUSED",refusal(lambda:encode(b)))
 b=copy.deepcopy(bodies["strict"]);b["source"]["source_sha256"]="0"*64;changed=decode(encode(b))["target_expression_sha256"];ck("SOURCE_CHANGE_CHANGES_ID_NOT_AUTHORITY",changed!=public["strict"]["target_expression_sha256"])
 x=decode(raws["strict"]);x["body"]["source"]["source_sha256"]="0"*64;ck("RESEALED_SOURCE_REQUIRED",refusal(lambda:decode(C.canonical(x))))
 db=out/"admission-refusal.sqlite";T.init(db);before=sha(db.read_bytes())
 ck("NO_HISTORICAL_TARGET_EXECUTION_ADMISSION",all(refusal(lambda raw=raw:T.submit(db,raw)) for raw in raws.values()))
 ck("REFUSAL_DB_UNCHANGED",sha(db.read_bytes())==before)
 ck("SOURCE_UNCHANGED",sha(a.panel.read_bytes())==PANEL and sha(a.ket03_receipt.read_bytes())==KET03)
 ck("OLD_CONTRACT_UNCHANGED_POST",C.parse(old).spec_sha256==ORIGINAL_SYNTH)
 summary={"status":"PASS_SCOPED_SOURCE_BOUND_TARGET_ONLY_EXPRESSION","runtime_version":__version__,"source_sha256":SOURCE,"panel_sha256":PANEL,"ket03_receipt_sha256":KET03,"manifest_sha256":MANIFEST,"catalog_sha256":CATALOG,"checks":checks,"check_count":len(checks),"target_structure_checks":check_count,"policies":public,"taskstore_refused_all":True,"private_empty_db_sha256":before,"elapsed_s":time.monotonic()-start,"scope":"Pure monthly target-only serialization with prior exposed FIZ source. Float mechanism membership and independent rational ranking diagnostic; exact equal-weight fractions. No economic return scoring, no data GET, no future observations accessible to compiler, historical availability UNKNOWN. Hash binds bytes not source authenticity; fixed local capture supplies source pins. Existing contract unchanged; new schema is not a Worker family, no admissible executable or real market data claim.","economic_runs":0,"new_scientific_results":0,"real_orders":0}
 h=save(out/"receipt.json",C.canonical(summary));print(json.dumps({"status":summary["status"],"checks":len(checks),"target_structure_checks":check_count,"receipt_sha256":h}))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("reference","panel","ket03-receipt","old-synthetic","output"):p.add_argument("--"+k,type=Path,required=True)
 main(p.parse_args())
