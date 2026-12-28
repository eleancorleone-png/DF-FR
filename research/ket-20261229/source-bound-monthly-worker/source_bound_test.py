"""One actual isolated prior strict 25bp path; no new financial experiment.
Predeclared reviewed profile, actual existing Worker, exact old result parity.
"""
import argparse,copy,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from df_fr_runtime import contract as C,task_store as T,worker as W,registry as R,batch_worker as B,source_bound_portfolio as S
from df_fr_runtime import __version__
MANIFEST="4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab"
CATALOG="caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842"
OLD_SYNTH="bc706589661bd1ad137922499def9b2c947bf120bb63af905b1685a906cf6e4d"
OLD_FABER="bb1f89d20972c46832c29b8d88baf22b237737b40620aaa17406a274f231621f"
HOLD5="dd10a742719bf84f3718ee8b254ec8daea949125492b0ff97cb82f05fe1bd188"
EQUAL="fd5f80824d181cd3b5077f88817214a863d3bd50fd11a42fa78fca7e394c24a3"
OLD_AGG="c8ca78b19f921b53a5cd78602baab2426ca901e74044d8a3b5207aa2ac68ffff"
def need(x,r):
 if not x:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def readpin(p,h):
 need(p.is_file() and not p.is_symlink(),"PATH");b=p.read_bytes();need(sha(b)==h,"PIN");return b
def save(p,x):
 b=C.canonical(x)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"READBACK");return sha(b)
def refuses(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):return True
 return False
def cli(out,name,*args):
 r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli",*map(str,args)],capture_output=True,timeout=90,check=False)
 (out/(name+".stdout")).write_bytes(r.stdout);(out/(name+".stderr")).write_bytes(r.stderr);return r
def main(a):
 os.umask(0o077);out=a.output;out.mkdir(mode=0o700,exist_ok=False);checks=[];start=time.monotonic()
 def ck(k,v):need(v,k);checks.append(k)
 old_syn=readpin(a.old_synthetic,OLD_SYNTH);old_fab=readpin(a.old_faber,OLD_FABER)
 ck("ORIGINAL_SYNTHETIC_PARSE",C.parse(old_syn).spec_sha256==OLD_SYNTH)
 ck("ORIGINAL_HISTORICAL_PARSE",C.parse(old_fab).spec_sha256==OLD_FABER)
 old=json.loads(readpin(a.old_aggregate,OLD_AGG))
 ck("FIXED_PRIOR_METRICS_EXACT",old["science_result"]["arms"]["strict"]["25"]==S.PRIOR)
 panel_raw=readpin(a.panel,S.PROFILE["panel_sha256"]);target_raw=readpin(a.strict,S.PROFILE["target_file_sha256"]);p=json.loads(panel_raw);t=json.loads(target_raw)
 ck("SOURCE_AND_TARGET_EXACT",len(S.validate_inputs(t,p))==60 and S.PROFILE["cost_bp"]==25)
 # Other complete policies receive shape-only controls, no economic calls.
 other=[]
 for path,h,label in ((a.hold5,HOLD5,"hold5"),(a.equal,EQUAL,"equal")):
  raw=readpin(path,h);x=json.loads(raw);ck(label+"_SEMANTICS_ONLY",len(S.semantic_inputs(x,p))==60)
  ck(label+"_UNREVIEWED_EXECUTION_REFUSED",refuses(lambda:S.capture(raw,panel_raw)));other.append({"policy":label,"target_file_sha256":h,"semantic_rows":60,"execution_admitted":False})
 def reseal(x):x["target_expression_sha256"]=C.digest(x["body"]);return x
 bad=copy.deepcopy(t);bad["body"]["rows"][0]["cash_weight"]="1/2";ck("NONZERO_CASH_REFUSES",refuses(lambda:S.semantic_inputs(reseal(bad),p)))
 bad=copy.deepcopy(t);bad["body"]["units"]["input_returns"]="MONTHLY_EXCESS_RETURN";ck("WRONG_RETURN_UNIT_REFUSES",refuses(lambda:S.semantic_inputs(reseal(bad),p)))
 bad=copy.deepcopy(t);bad["body"]["rows"][0]["available_at"]="2019-12-31";ck("INVENTED_KNOWN_AVAILABILITY_REFUSES",refuses(lambda:S.semantic_inputs(reseal(bad),p)))
 bad=copy.deepcopy(t);bad["body"]["rows"][0]["last_observation_month"]=202001;ck("LOOKAHEAD_REFUSES",refuses(lambda:S.semantic_inputs(reseal(bad),p)))
 bad=copy.deepcopy(t);bad["body"]["source"]["source_sha256"]="0"*64;ck("WRONG_SOURCE_REFUSES",refuses(lambda:S.semantic_inputs(reseal(bad),p)))
 bad=copy.deepcopy(t);bad["body"]["mechanism"]["policy_id"]="BOGUS";ck("WRONG_MECHANISM_PROFILE_REFUSES",refuses(lambda:S.validate_inputs(reseal(bad),p)))
 badp=copy.deepcopy(p);badp["ticks"][12][0]+=1;bad=copy.deepcopy(t);bad["body"]["source"]["panel_sha256"]=C.digest(badp);ck("RESEALED_PANEL_AND_TARGET_REFUSE",refuses(lambda:S.validate_inputs(reseal(bad),badp)))
 raw=S.capture(target_raw,panel_raw);spec=C.parse(raw)
 ck("BOUND_SPEC_AND_STD_LIB",spec.spec_sha256==sha(raw) and B.dependency(spec) is None)
 obj=json.loads(raw);obj["profile_sha256"]="0"*64;ck("WRONG_PROFILE_REFUSES",refuses(lambda:C.parse(C.canonical(obj))))
 lock={"scope":S.SCOPE,"profile_id":S.PROFILE_ID,"profile":S.PROFILE,"protocol_sha256":C.digest(S.PROFILE),"source_bound_module_sha256":S.module_sha(),"spec_sha256":spec.spec_sha256,"run_id":spec.run_id,"other_policies":other,"one_fixed_cost_path":True,"no_new_science":True}
 lh=save(out/"pre-main-lock.json",lock)
 with (out/"spec-private.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 db=out/"tasks.sqlite";T.init(db);W.init(db);R.init(db)
 ck("GENERIC_REFUSES",refuses(lambda:T.submit(db,raw)))
 x=T.submit(db,raw,_captured_experiment=True);y=T.submit(db,raw,_captured_experiment=True)
 ck("ADMIT_ONCE",x["status"]=="ADMITTED" and y["status"]=="ALREADY_ADMITTED" and x["task_key"]==y["task_key"])
 save(out/"admission.json",{"first":x,"duplicate":y,"lock_sha256":lh})
 r=cli(out,"worker","worker-batch",db,"ket-sourcebound-worker","--max-tasks","1")
 ck("WORKER_EXIT",r.returncode==0 and r.stderr==b"");w=json.loads(r.stdout)
 ck("ONE_PERSISTED_COMMIT",w["attempted"]==1 and w["outcomes"][0]["status"]=="COMMITTED" and w["outcomes"][0]["generation"]==1)
 f=T.inspect(db,x["task_key"]);receipt=f["receipt"];m=receipt["result"]["metrics"]
 ck("VERIFIED_RECEIPT",f["state"]=="COMPLETED" and S.verified_receipt(spec,receipt))
 delta=max(abs(m[k]-S.PRIOR[k]) for k in S.PRIOR)
 ck("PRIOR_ONE_PATH_PARITY",S.close(m,S.PRIOR) and S.close(m,old["science_result"]["arms"]["strict"]["25"]))
 ck("REGISTRY_REFUSED",refuses(lambda:R.register(db,"KET-SOURCEBOUND",1,x["task_key"],1,1,2)))
 before=sha(db.read_bytes())
 def no_primary(*args,**kwargs):raise AssertionError("NO_PRIMARY_REPLAY")
 S.actual=no_primary
 rep=W.run_claimed(db,x["task_key"],"ket-sourcebound-worker",1);ck("REPLAY_NO_PRIMARY",rep["status"]=="REPLAY" and rep["receipt"]==receipt)
 with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+z).fetchone()[0] for z in ("tasks","receipts","fixture_worker_claims","research_assets")]
 ck("COUNTS",counts==[1,1,1,0])
 p=cli(out,"status","runtime-status",db,"--ura-root",a.reference,"--ura-manifest-sha256",MANIFEST,"--ura-topic-catalog-sha256",CATALOG);ck("CLI_STATUS",p.returncode==0)
 model=json.loads(p.stdout);details=model["research_task_details"]
 ck("ACCURATE_HISTORY_SCOPE",len(model["domains"])==7 and len(details)==1 and details[0]["classification"]==S.SCOPE and details[0]["target_expression_sha256"]==S.PROFILE["target_expression_sha256"] and details[0]["result_summary"]["scientific_result"] is False)
 ck("NO_DECISION_ESA",details[0]["decision_eligible"] is False and details[0]["esa_granted"] is False)
 ck("PROJECTION_COUNT",any(v["key"]=="source-bound-full-risk-receipts" and v["value"]==1 for v in model["domains"]["research"]))
 ck("REOPEN_DB_UNCHANGED",sha(db.read_bytes())==before and B.run(db,"ket-sourcebound-worker",1)["attempted"]==0 and sha(db.read_bytes())==before)
 ck("ORIGINAL_CONTRACTS_REMAIN",C.parse(old_syn).spec_sha256==OLD_SYNTH and C.parse(old_fab).spec_sha256==OLD_FABER and sha(a.old_synthetic.read_bytes())==OLD_SYNTH and sha(a.old_faber.read_bytes())==OLD_FABER)
 ck("SOURCE_AND_LOCK_UNCHANGED",sha(a.panel.read_bytes())==S.PROFILE["panel_sha256"] and sha(a.strict.read_bytes())==S.PROFILE["target_file_sha256"] and sha((out/"pre-main-lock.json").read_bytes())==lh)
 final={"status":"PASS_SCOPED_SOURCE_BOUND_WORKER_ENGINEERING","version":__version__,"checks":checks,"check_count":len(checks),"profile":S.PROFILE,"spec_sha256":spec.spec_sha256,"result_sha256":receipt["result_sha256"],"receipt_sha256":C.digest(receipt),"private_db_sha256":before,"lock_sha256":lh,"actual_worker_runs":1,"task_counts":counts,"old_exact_numeric_metrics":m==S.PRIOR,"max_absolute_prior_metric_difference":delta,"aggregate_only_metrics":m,"other_policies":other,"elapsed_s":time.monotonic()-start,"scope":"One reviewed exposed historical strict full-risk 25bp path, no new market data, search or independent science. Same prior fixed target and Faber step; no cash return assumptions, historical availability UNKNOWN; not executable qualification, no trading. Reviewed profile pins not generic caller authority.","new_scientific_results":0,"real_orders":0}
 h=save(out/"receipt.json",final);print(json.dumps({"status":final["status"],"checks":len(checks),"receipt_sha256":h,"prior_max_abs":delta}))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("reference","panel","strict","hold5","equal","old-synthetic","old-faber","old-aggregate","output"):p.add_argument("--"+k,type=Path,required=True)
 main(p.parse_args())
