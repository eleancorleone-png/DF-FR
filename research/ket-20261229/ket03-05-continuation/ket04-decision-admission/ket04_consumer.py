"""KET01 bounded synthetic knowledge consumption using the existing portfolio fixture.
No real market, qualification, or new search. Source-bound engineering only."""
import argparse,copy,json,os,subprocess,sys,hashlib
from pathlib import Path
from fractions import Fraction as F
from df_fr_runtime import ura_reference as U,portfolio_target as P,contract as C,task_store as T,worker as W,registry as R,batch_worker as B
from df_fr_runtime import __version__
MANIFEST="4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab"
CATALOG="caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842" # replaced below
MAP="72303f133855c15081d2fa1b3d8bc199ed5b4dea8e961d062bd8d6b6f09f903c"
REFS={
"URA-X06-SR02-TRANSFER-20261227-1":("ea309d6d18b4e609c8dc82f0e3e8489037ab7ab3cb8d1f5b5a3ab2a9c5bdc492","SCOPE_AND_MATURITY_PRINCIPLE"),
"URA-FUSION-F02-CONDITIONAL-OPPORTUNITY-SLATES-20261228-1":("b282ee29f124cb1dd6ce51a65fa8f17e4e358023a7e2602899e44456f0bcc3ff","HISTORICAL_LIMIT_NOT_POSITIVE_PRIOR"),
"URA-FUSION-F03-EXUS-CONTEXTUAL-TRANSFER-20261228-1":("c1017f89a9d65b9193d15b3ed43999667eda26a86777631841da38864d6f25f7","HISTORICAL_LIMIT_NOT_POSITIVE_PRIOR")}
WEIGHTS=(["1/2","0/1"],["3/8","1/8"],["1/4","1/4"],["1/8","3/8"])
DRAW=(F(1,5),F(3,5))
DEV=(0,1,2,3) # fixed artificial ranking, not financial scores
CTX={"kind":"SYNTHETIC_KET01_NOT_MARKET","source":C.digest(P.fixture()),"domain":"SYNTHETIC_TWO_RISK_SLEEVES","signal":"ARTIFICIAL_DEVELOPMENT_RANK","cadence":"MONTHLY","clock":"LOGICAL_SYNTHETIC","fee_bp_per_l1":10,"criterion":"ARTIFICIAL_RANK_STRICTLY_ABOVE_ZERO"}
CUTOFF=5
def need(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):
 with p.open("xb") as f:f.write(C.canonical(x));f.flush();os.fsync(f.fileno())
 return sha(p.read_bytes())
def resolve(root):
 m,a,_,p,_,_,d,_=U.load(root,MANIFEST,CATALOG);all_={**a,**d}
 need(len(a)==118 and len(d)==101 and len(p)==10 and len(all_)==219,"COUNTS")
 need(sha(U.enc({k:v["content_hash"] for k,v in all_.items()}))==MAP,"ALL_ID_HASH_MAP")
 out={}
 for k,(h,role) in REFS.items():
  found=U.lookup(root,k,MANIFEST,CATALOG);record=found["asset"]
  need(record["asset_id"]==k and record["content_hash"]==h and record["reuse_scope"]==["research"] and record["real_execution_authorized"] is False,"ASSET_ACTUAL_BINDING")
  out[k]={"asset_id":k,"content_hash":h,"role":role}
 return out
def valid_refs(refs):
 need(type(refs) is dict and set(refs)==set(REFS),"REF_ID")
 for k,(h,role) in REFS.items():
  need(refs[k]=={"asset_id":k,"content_hash":h,"role":role},"REF_HASH_OR_ROLE")
def make_candidates():
 out=[]
 for i,w in enumerate(WEIGHTS):
  b={"context":CTX,"risk_weights":w,"ordinal":i}
  out.append({"candidate_id":C.digest(b),**b})
 return out
def choose(refs,apply_prior,evidence):
 valid_refs(refs);candidates=make_candidates()
 need(type(apply_prior) is bool,"PRIOR_SWITCH")
 need(type(evidence) is dict and set(evidence)=={"scope","context","known","available","status","artificial_prior","source_asset_id"},"FEEDBACK_SHAPE")
 need(evidence["scope"]=="FIXED_ARTIFICIAL_ENGINEERING_FEEDBACK_NOT_FINANCIAL" and evidence["source_asset_id"]==list(REFS)[0],"FEEDBACK_ROLE")
 need(evidence["artificial_prior"]==[1,2,4,8],"PRIOR_FIXED")
 # SR02 motivates this *artificial* matched-scope guard. F02/F03 are
 # explicitly negative/unresolved historical domain constraints, not
 # positive weights or global vetoes. All four options stay available.
 reason="MATCHED_ARTIFICIAL_MATURE_PRIOR"
 if not apply_prior:reason="NEUTRAL_CONTROL"
 elif evidence["context"]!=CTX:reason="SCOPE_MISMATCH_NEUTRAL"
 elif evidence["status"]=="UNKNOWN":reason="UNKNOWN_NEUTRAL"
 elif evidence["status"]!="MATURED" or type(evidence["known"]) is not int or type(evidence["available"]) is not int or not 0<=evidence["known"]<=evidence["available"]<=CUTOFF:reason="NOT_MATURED_NEUTRAL"
 prior=evidence["artificial_prior"] if reason=="MATCHED_ARTIFICIAL_MATURE_PRIOR" else [1,1,1,1]
 remain=list(range(4));offered=[]
 for r in DRAW:
  cum=0;total=sum(prior[j] for j in remain)
  for j in remain:
   cum+=prior[j]
   if r*total<cum:
    offered.append(j);remain.remove(j);break
 need(len(set(offered))==2,"BUDGET_DISTINCT")
 winner=max(offered,key=lambda j:(DEV[j],-j))
 selected=winner if DEV[winner]>0 else None
 w=WEIGHTS[selected] if selected is not None else ["0/1","0/1"]
 exp={"policy":"DECLARED_RISK_WEIGHTS_RESIDUAL_CASH_V1","cadence":"MONTHLY","targets":[{"month":m,"known":k,"risk_weights":list(w) if i<2 else ["0/1","0/1"]} for i,(m,k) in enumerate(zip(P.MONTHS,P.KNOWN))]}
 return {"scope":"KET01_SYNTHETIC_ENGINEERING_ONLY","context":CTX,"knowledge_refs":refs,"apply_prior":apply_prior,"feedback":evidence,"prior_used":prior,"reason":reason,"candidate_pool":candidates,"budget":2,"draws":[str(x) for x in DRAW],"artificial_dev_scores":list(DEV),"offered_ordinals":offered,"selected_ordinal":selected,"selected_candidate_id":candidates[selected]["candidate_id"] if selected is not None else None,"expression":exp}
def evidence():
 return {"scope":"FIXED_ARTIFICIAL_ENGINEERING_FEEDBACK_NOT_FINANCIAL","context":copy.deepcopy(CTX),"known":2,"available":4,"status":"MATURED","artificial_prior":[1,2,4,8],"source_asset_id":list(REFS)[0]}
def capture_locked(lock_bytes, lock_sha256, refs, arm, proposed_expression, proposed_run_id):
 """Validate the immutable synthetic decision before the existing capture/admission.
 This is a trusted KET orchestration guard, not generic Worker provenance/authentication.
 """
 need(type(lock_bytes) is bytes and len(lock_bytes)<=C.LIMIT_BYTES,"KET_LOCK_SIZE")
 need(type(lock_sha256) is str and sha(lock_bytes)==lock_sha256,"KET_LOCK_PIN")
 lock=json.loads(lock_bytes)
 need(C.canonical(lock)==lock_bytes,"KET_LOCK_CANONICAL")
 need(type(lock) is dict and set(lock)=={"scope","all_assets_map_sha256","manifest_sha256","catalog_sha256","controls"},"KET_LOCK_FIELDS")
 need(lock["scope"]=="ENGINEERING_DECISION_LOCK_NOT_FINANCIAL" and lock["all_assets_map_sha256"]==MAP and lock["manifest_sha256"]==MANIFEST and lock["catalog_sha256"]==CATALOG,"KET_LOCK_SOURCE")
 valid_refs(refs)
 need(arm in ("neutral","matched"),"KET_ARM")
 e=evidence()
 expected={"neutral":choose(refs,False,e),"matched":choose(refs,True,e)}
 bad=copy.deepcopy(e);bad["context"]["domain"]="OTHER_ARTIFICIAL_DOMAIN";expected["mismatch"]=choose(refs,True,bad)
 bad=copy.deepcopy(e);bad["status"]="UNKNOWN";expected["unknown"]=choose(refs,True,bad)
 bad=copy.deepcopy(e);bad["available"]=CUTOFF+1;expected["immature"]=choose(refs,True,bad)
 need(C.canonical(lock["controls"])==C.canonical(expected),"KET_LOCK_DECISIONS")
 d=expected[arm]
 need(C.canonical(proposed_expression)==C.canonical(d["expression"]),"KET_LOCK_TARGET")
 need(proposed_run_id=="ket01-"+C.digest(d),"KET_LOCK_RUN_ID")
 return P.capture(d["expression"],proposed_run_id)

def refusal(fn):
 try:fn()
 except ValueError:return True
 return False
def cli(out,name,*args):
 r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli",*map(str,args)],capture_output=True,timeout=60,check=False)
 (out/(name+".stdout")).write_bytes(r.stdout);(out/(name+".stderr")).write_bytes(r.stderr)
 return r
def main(root,out):
 os.umask(0o077);out.mkdir(mode=0o700,exist_ok=False)
 refs=resolve(root);checks=[]
 def ck(k,x):need(x,k);checks.append(k)
 e=evidence();neutral=choose(refs,False,e);matched=choose(refs,True,e)
 bad=copy.deepcopy(e);bad["context"]["domain"]="OTHER_ARTIFICIAL_DOMAIN";mismatch=choose(refs,True,bad)
 bad=copy.deepcopy(e);bad["status"]="UNKNOWN";unknown=choose(refs,True,bad)
 bad=copy.deepcopy(e);bad["available"]=CUTOFF+1;immature=choose(refs,True,bad)
 ck("ALL219_MAP",len(refs)==3)
 ck("CLI_REAL_REFERENCE",cli(out,"lookup","ura-reference",root,list(REFS)[1],"--manifest-sha256",MANIFEST,"--topic-catalog-sha256",CATALOG).returncode==0)
 ck("CLI_LEGACY_LIMIT_REFUSES",cli(out,"legacy","ura-reference",root,list(REFS)[1],"--manifest-sha256",MANIFEST).returncode!=0)
 ck("CLI_BAD_CATALOG_REFUSES",cli(out,"bad-pin","ura-reference",root,list(REFS)[1],"--manifest-sha256",MANIFEST,"--topic-catalog-sha256","0"*64).returncode!=0)
 ck("CLI_UNKNOWN_TOPIC_REFUSES",cli(out,"unknown","ura-reference",root,"NOT_A_TOPIC","--manifest-sha256",MANIFEST,"--topic-catalog-sha256",CATALOG).returncode!=0)
 wrong=copy.deepcopy(refs);wrong[list(REFS)[0]]["content_hash"]="0"*64
 ck("BAD_KNOWLEDGE_HASH_REFUSES",refusal(lambda:choose(wrong,True,e)))
 wrong=copy.deepcopy(refs);wrong[list(REFS)[1]]["role"]="SCOPE_AND_MATURITY_PRINCIPLE"
 ck("WRONG_ROLE_REFUSES",refusal(lambda:choose(wrong,True,e)))
 ck("MATCHED_DECISION_CHANGED",neutral["selected_ordinal"]==2 and matched["selected_ordinal"]==3 and neutral["offered_ordinals"]==[0,2] and matched["offered_ordinals"]==[2,3])
 ck("SAME_CONTEXT_AND_BUDGET",neutral["candidate_pool"]==matched["candidate_pool"] and neutral["draws"]==matched["draws"] and neutral["context"]==matched["context"] and neutral["artificial_dev_scores"]==matched["artificial_dev_scores"])
 ck("FALLBACKS_NEUTRAL",all(x["prior_used"]==[1]*4 and x["expression"]==neutral["expression"] and x["offered_ordinals"]==neutral["offered_ordinals"] for x in (mismatch,unknown,immature)))
 ck("NO_PERMANENT_EXCLUSION",all(len(x["candidate_pool"])==4 for x in (neutral,matched,mismatch,unknown,immature)))
 controls={"neutral":neutral,"matched":matched,"mismatch":mismatch,"unknown":unknown,"immature":immature}
 lock={"scope":"ENGINEERING_DECISION_LOCK_NOT_FINANCIAL","all_assets_map_sha256":MAP,"manifest_sha256":MANIFEST,"catalog_sha256":CATALOG,"controls":controls}
 lock_sha=save(out/"decision-lock.json",lock)
 db=out/"tasks.sqlite";T.init(db);W.init(db);R.init(db)
 specs={}
 for arm,d in (("neutral",neutral),("matched",matched)):
  run_id="ket01-"+C.digest(d)
  raw=capture_locked((out/"decision-lock.json").read_bytes(),lock_sha,refs,arm,d["expression"],run_id);s=C.parse(raw)
  ck(arm+"_EXPRESSION_BOUND",s.run_id==run_id and s.expression()==d["expression"] and len(raw)<=C.LIMIT_BYTES and B.dependency(s) is None)
  ck(arm+"_GENERIC_REFUSES",refusal(lambda:T.submit(db,raw)))
  adm=T.submit(db,raw,_captured_experiment=True);dup=T.submit(db,raw,_captured_experiment=True)
  ck(arm+"_ADMISSION_ONCE",adm["status"]=="ADMITTED" and dup["status"]=="ALREADY_ADMITTED" and adm["task_key"]==dup["task_key"])
  (out/(arm+"-spec.json")).write_bytes(raw)
  specs[arm]={"task_key":adm["task_key"],"spec_sha256":s.spec_sha256,"run_id":run_id,"decision_sha256":C.digest(d)}
 save(out/"admission.json",specs)
 ck("TWO_DISTINCT_TASKS",specs["neutral"]["task_key"]!=specs["matched"]["task_key"])
 # One actual bounded existing Worker; no direct economic call.
 r=cli(out,"worker","worker-batch",db,"ket01-worker","--max-tasks","2")
 ck("WORKER_EXIT",r.returncode==0 and r.stderr==b"")
 result=json.loads(r.stdout);ck("TWO_COMMITTED",result["attempted"]==2 and all(x["status"]=="COMMITTED" and x["generation"]==1 for x in result["outcomes"]))
 before=sha(db.read_bytes());receipts={}
 for arm,spec in specs.items():
  raw=(out/(arm+"-spec.json")).read_bytes();s=C.parse(raw);f=T.inspect(db,spec["task_key"]);receipt=f["receipt"]
  ck(arm+"_RECEIPT",f["state"]=="COMPLETED" and P.verified_receipt(s,receipt) and receipt["run_id"]==spec["run_id"] and not receipt["result"]["scientific_result"])
  ck(arm+"_REGISTRY_REFUSED",refusal(lambda:R.register(db,"KET01-"+arm,1,spec["task_key"],1,1,2)))
  receipts[arm]=receipt
 ck("TARGET_AND_RESULT_CHANGED",receipts["neutral"]["result"]["rows"][0]["target"]!=receipts["matched"]["result"]["rows"][0]["target"] and receipts["neutral"]["result_sha256"]!=receipts["matched"]["result_sha256"])
 def no_compute(*a,**kw):raise AssertionError("PRIMARY_REPLAY")
 P.actual=no_compute
 for arm,spec in specs.items():
  rep=W.run_claimed(db,spec["task_key"],"ket01-worker",1);ck(arm+"_REPLAY_NO_PRIMARY",rep["status"]=="REPLAY" and rep["receipt"]==receipts[arm])
 with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+x).fetchone()[0] for x in ("tasks","receipts","fixture_worker_claims","research_assets")]
 ck("COUNTS_NO_ASSETS",counts==[2,2,2,0])
 proj=cli(out,"status","runtime-status",db,"--ura-root",root,"--ura-manifest-sha256",MANIFEST,"--ura-topic-catalog-sha256",CATALOG)
 ck("CLI_STATUS",proj.returncode==0);model=json.loads(proj.stdout)
 ck("SEVEN_DOMAINS_NO_ESA",len(model["domains"])==7 and len(model["research_task_details"])==2 and all(not d["decision_eligible"] and not d["esa_granted"] for d in model["research_task_details"]))
 ck("DB_UNCHANGED",sha(db.read_bytes())==before)
 ck("NO_REPEAT_DRAIN",B.run(db,"ket01-worker",2)["attempted"]==0 and sha(db.read_bytes())==before)
 final={"status":"PASS_SCOPED_KET01_SYNTHETIC_KNOWLEDGE_CONSUMPTION","version":__version__,"checks":checks,"check_count":len(checks),"actual_reference_count":219,"asset_map_sha256":MAP,"manifest_sha256":MANIFEST,"catalog_sha256":CATALOG,"lock_sha256":lock_sha,"task_counts":counts,"db_sha256":before,"specs":specs,"receipts":receipts,"scope":"Artificial controlled decision effect only; no real market, economic inference, qualification or production deployment","real_orders":0,"new_scientific_results":0}
 save(out/"receipt.json",final);print(json.dumps({"status":final["status"],"checks":len(checks),"receipt_sha256":sha((out/"receipt.json").read_bytes())}))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--reference",type=Path,required=True);p.add_argument("--workdir",type=Path,required=True);a=p.parse_args();main(a.reference,a.workdir)
