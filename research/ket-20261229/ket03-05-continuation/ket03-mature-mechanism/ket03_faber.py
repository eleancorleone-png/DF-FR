"""KET03 one sealed historical Faber engineering migration, research only.
No new data acquisition, search, qualification, or economic claim. Sole fixed adapter.
"""
import argparse,hashlib,json,os,sys,subprocess,time
from pathlib import Path
from df_fr_runtime import ura_reference as U,contract as C,task_store as T,worker as W,registry as R,batch_worker as B,faber_fixed as F,faber_compute as FC,faber_capture as CAP
from df_fr_runtime import __version__
MANIFEST="4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab"
CATALOG="caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842"
MAP="72303f133855c15081d2fa1b3d8bc199ed5b4dea8e961d062bd8d6b6f09f903c"
SOURCE="1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"
SOURCE_RECEIPT="8b96765fe3e66a034a389937dd8c7445ae76906d23bf05421cd2908f60775982"
OLD_AGG="c8ca78b19f921b53a5cd78602baab2426ca901e74044d8a3b5207aa2ac68ffff"
PANEL="7fa562c804a89a16663177f9e65c65b236012535e5d9f127fedb94a3b9d60ab2"
SPEC="bb1f89d20972c46832c29b8d88baf22b237737b40620aaa17406a274f231621f"
RESULT="d55aef0e1a9c432d0955113668271fcc83db69be69b84726a18f0fe094fe10f5"
REFS={
"URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1":("4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70","MECHANISM_FORMULA_AND_SCOPE"),
"URA-EBR-R-FABER-INDUSTRY10-HOLD5-20261228-1":("fa41338b081001d073ced9f26c3f21aac8699087838dc32fe831376d68f896eb","MANDATORY_NEGATIVE_HISTORICAL_COMPARATOR_NOT_VETO"),
"URA-EBR-R-FABER-SEALED-WORKER-TRANSFER-20261228-1":("eadd1b2329070eb63aad95ab7f9cd50e32ec906de1fe7f2b543057488f37cb1f","FIXED_ENGINEERING_BASELINE") }
def need(x,r):
 if not x:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):
 b=C.canonical(x)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"LOCK_READBACK")
 return sha(b)
def readpin(p,h):
 need(p.is_file() and not p.is_symlink(),"PIN_PATH");b=p.read_bytes();need(sha(b)==h,"PIN_MISMATCH");return b
def resolve(root):
 m,a,_,p,_,_,d,_=U.load(root,MANIFEST,CATALOG)
 need(len(a)==118 and len(d)==101 and len(p)==10 and sha(U.enc({k:v["content_hash"] for k,v in {**a,**d}.items()}))==MAP,"REFERENCE_MAP")
 got={}
 for k,(h,role) in REFS.items():
  item=U.lookup(root,k,MANIFEST,CATALOG);asset=item["asset"];topic=item["research_topic_reference"]
  need(asset["asset_id"]==k and asset["content_hash"]==h and asset["reuse_scope"]==["research"] and asset["real_execution_authorized"] is False,"KNOWLEDGE_ID")
  need(topic["scope"]=="REFERENCE_ONLY_NOT_EXPERIMENT_POOL" and topic["esa_granted"] is False and topic["task_admission"] is False,"KNOWLEDGE_SCOPE")
  got[k]={"content_hash":h,"role":role,"result_commit":topic["result_commit"],"result_ref":topic["result_ref"],"result_sha256":topic["result_sha256"]}
 return got
def choose(got):
 need(type(got) is dict and set(got)==set(REFS),"EXACT_KNOWLEDGE_SET")
 need(all(got[k]["content_hash"]==h and got[k]["role"]==role for k,(h,role) in REFS.items()),"WRONG_KNOWLEDGE_ID_OR_ROLE")
 need(got[list(REFS)[2]]["result_sha256"]==OLD_AGG,"BASELINE_RESULT_PIN")
 # No induction, ranking/parameter search or new adapter. Negative evidence selects
 # the required comparison bundle, never suppresses its research arm.
 return {"adapter":F.ADAPTER,"source_pin":SOURCE,"historical_panel_kind":"FIXED_EXPOSED_HISTORICAL_ONLY","protocol_sha256":F.PROTOCOL_SHA,"kernel_sha256":F.KERNEL_SHA,"capture_sha256":F.CAPTURE_SHA,"compute_sha256":F.COMPUTE_SHA,"arms":F.BUDGET["arms"],"costs_bps":F.BUDGET["costs_bps"],"prior_negative_not_veto":True,"scope":"EXPOSED_HISTORICAL_ENGINEERING_MIGRATION_ONLY"}
def refuse(fn):
 try:fn()
 except ValueError:return True
 return False
def cli(out,name,*args):
 r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli",*map(str,args)],capture_output=True,timeout=90,check=False)
 (out/(name+".stdout")).write_bytes(r.stdout);(out/(name+".stderr")).write_bytes(r.stderr)
 return r
def main(args):
 os.umask(0o077);out=args.output;out.mkdir(mode=0o700,exist_ok=False);checks=[]
 def ck(k,v):need(v,k);checks.append(k)
 start=time.monotonic()
 got=resolve(args.reference);choice=choose(got);F.verify_artifacts()
 wrong=json.loads(json.dumps(got));wrong[list(REFS)[0]]["content_hash"]="0"*64
 ck("WRONG_KNOWLEDGE_HASH_REFUSED_BEFORE_CAPTURE",refuse(lambda:choose(wrong)))
 wrong=json.loads(json.dumps(got));wrong[list(REFS)[1]]["role"]="POSITIVE_PRIOR"
 ck("WRONG_NEGATIVE_ROLE_REFUSED_BEFORE_CAPTURE",refuse(lambda:choose(wrong)))
 ck("MISSING_KNOWLEDGE_REFUSED_BEFORE_CAPTURE",refuse(lambda:choose({})))
 source_receipt=json.loads(readpin(args.source_receipt,SOURCE_RECEIPT))
 ck("PRIVATE_EXISTING_SOURCE_RECEIPT",source_receipt["sha256"]==SOURCE and source_receipt["bytes"]==116861 and source_receipt["http_status"]==200)
 old=json.loads(readpin(args.prior_aggregate,OLD_AGG));ck("OLD_AGGREGATE_PIN",old["verified"]["result_sha256"]==RESULT and old["admission"]["payload_sha256"]==SPEC and old["admission"]["capture"]["panel_sha256"]==PANEL)
 pre={"status":"LOCKED_BEFORE_SOURCE_CAPTURE","manifest_sha256":MANIFEST,"catalog_sha256":CATALOG,"asset_map_sha256":MAP,"knowledge":got,"mechanism":choice,"source_receipt_sha256":SOURCE_RECEIPT,"prior_aggregate_sha256":OLD_AGG,"expected_panel_sha256":PANEL,"expected_spec_sha256":SPEC,"expected_result_sha256":RESULT,"worker_version":__version__,"new_data_gets":0,"scope":"Prior legal private FIZ history Jan2019-Dec2024, 72 monthly observations; not frozen, not independent OOS or real execution"}
 pre_sha=save(out/"knowledge-lock.json",pre)
 # Sole exact official private source capture. Raw panel never emitted to stdout.
 cap=CAP.private_capture(args.source,out/"panel-private.json")
 ck("ACTUAL_PRIVATE_CAPTURE",cap["source_sha256"]==SOURCE and cap["panel_sha256"]==PANEL and cap["panel_months"]==72 and cap["new_gets"]==0)
 save(out/"capture-receipt.json",cap)
 panel=json.loads(readpin(out/"panel-private.json",PANEL));raw=F.capture_panel(panel);s=C.parse(raw)
 ck("FIXED_SPEC_IDENTITY",s.spec_sha256==SPEC and s.run_id=="faber-transfer-2020-24-001" and B.dependency(s) is None and len(raw)<=C.LIMIT_BYTES)
 with (out/"spec-private.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 link={"pre_admission_knowledge_lock_sha256":pre_sha,"source_sha256":SOURCE,"panel_sha256":PANEL,"spec_sha256":SPEC,"run_id":s.run_id,"binding_scope":"External trusted local pre-admission lock. Existing worker independently verifies fixed spec/artifacts, not URA lock."}
 link_sha=save(out/"admission-link.json",link)
 db=out/"tasks.sqlite";T.init(db);W.init(db);R.init(db)
 ck("GENERIC_REFUSED",refuse(lambda:T.submit(db,raw)))
 a=T.submit(db,raw,_captured_experiment=True);b=T.submit(db,raw,_captured_experiment=True)
 ck("ADMITTED_ONCE",a["status"]=="ADMITTED" and b["status"]=="ALREADY_ADMITTED" and a["task_key"]==b["task_key"])
 save(out/"admission-public.json",{"admission":a,"repeat":b,"admission_link_sha256":link_sha})
 r=cli(out,"worker","worker-batch",db,"ket03-faber-worker","--max-tasks","1");ck("WORKER_EXIT",r.returncode==0 and r.stderr==b"")
 w=json.loads(r.stdout);ck("ONE_COMMITTED",w["attempted"]==1 and w["outcomes"][0]["status"]=="COMMITTED" and w["outcomes"][0]["generation"]==1)
 f=T.inspect(db,a["task_key"]);receipt=f["receipt"];ck("PERSISTED_FIXED_RECEIPT",f["state"]=="COMPLETED" and F.verified_receipt(s,receipt))
 ck("EXACT_PRIOR_ECONOMICS",receipt["result_sha256"]==RESULT and receipt["result"]==old["science_result"])
 ck("REGISTRY_REFUSED",refuse(lambda:R.register(db,"KET03-FABER",1,a["task_key"],1,1,2)))
 before=sha(db.read_bytes())
 def no_compute(*a,**kw):raise AssertionError("PRIMARY_REPLAY")
 FC.compute=no_compute
 rep=W.run_claimed(db,a["task_key"],"ket03-faber-worker",1);ck("REOPEN_REPLAY_NO_PRIMARY",rep["status"]=="REPLAY" and rep["receipt"]==receipt)
 with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+x).fetchone()[0] for x in ("tasks","receipts","fixture_worker_claims","research_assets")]
 ck("COUNTS",counts==[1,1,1,0])
 p=cli(out,"status","runtime-status",db,"--ura-root",args.reference,"--ura-manifest-sha256",MANIFEST,"--ura-topic-catalog-sha256",CATALOG);ck("CLI_STATUS",p.returncode==0)
 model=json.loads(p.stdout);details=model["research_task_details"]
 ck("SEVEN_DOMAINS_NO_ESA",len(model["domains"])==7 and len(details)==1 and details[0]["decision_eligible"] is False and details[0]["esa_granted"] is False)
 ck("REOPEN_UNCHANGED",sha(db.read_bytes())==before and B.run(db,"ket03-faber-worker",1)["attempted"]==0 and sha(db.read_bytes())==before)
 ck("SOURCE_UNCHANGED",sha(args.source.read_bytes())==SOURCE and sha(args.source_receipt.read_bytes())==SOURCE_RECEIPT and sha(args.prior_aggregate.read_bytes())==OLD_AGG)
 ck("LOCK_UNCHANGED",sha((out/"knowledge-lock.json").read_bytes())==pre_sha and sha((out/"admission-link.json").read_bytes())==link_sha)
 result={"status":"PASS_SCOPED_KET03_HISTORICAL_ENGINEERING_MIGRATION","checks":checks,"check_count":len(checks),"version":__version__,"manifest_sha256":MANIFEST,"catalog_sha256":CATALOG,"knowledge_lock_sha256":pre_sha,"admission_link_sha256":link_sha,"source_sha256":SOURCE,"panel_sha256":PANEL,"spec_sha256":SPEC,"result_sha256":RESULT,"prior_aggregate_sha256":OLD_AGG,"task_key":a["task_key"],"run_id":s.run_id,"actual_worker_runs":1,"task_counts":counts,"private_db_sha256":before,"actual_aggregate_receipt_sha256":C.digest(receipt),"elapsed_s":time.monotonic()-start,"scope":"Existing sealed 3 arms ×4 costs, 72 months/60 evaluated, no widened experiment, exact prior aggregate intentionally verified; this is engineering migration, no new scientific evidence, no independent OOS or executable fills; external knowledge lock not natively revalidated by worker.","new_data_gets":0,"new_scientific_results":0,"real_orders":0}
 digest=save(out/"receipt.json",result);print(json.dumps({"status":result["status"],"checks":len(checks),"receipt_sha256":digest}))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("reference","source","source-receipt","prior-aggregate","output"):p.add_argument("--"+k,type=Path,required=True)
 main(p.parse_args())
