"""KET06 exact bounded research-only composition handoff to existing PortfolioSpec.
No venue, account, real match, orders, strategy search or financial inference.
"""
import argparse,copy,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from fractions import Fraction as Q
from df_fr_runtime import ura_reference as U,portfolio_target as P,contract as C,task_store as T,worker as W,registry as R,batch_worker as B
from df_fr_runtime import __version__
MANIFEST="4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab"
CATALOG="caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842"
MAP="72303f133855c15081d2fa1b3d8bc199ed5b4dea8e961d062bd8d6b6f09f903c"
REFS={
"URA-X06-SR04-TRANSFER-20261227-1":("ed5c3aee89d406ddf21f0012c8ce422d39e1983cb9bdfeaeed88b03d08062fcb","CONDITIONAL_NET_TARGET_MOVEMENT_NOT_FILL"),
"URA-X06-SR04-X06F-TARGET-MOVEMENT-20261227-1":("8ad7ff24bd583ee9dc44163b074483978211d152de1af7ca6749e02950dee28c","NEGATIVE_ZERO_OPPORTUNITY_NO_ASSUMED_SAVING")}
CTX={"domain":"SYNTHETIC_SHARED_PORTFOLIO_TARGET_ONLY","source_sha256":C.digest(P.fixture()),"clock":P.CLOCK,"cadence":"MONTHLY","fee_unit":"BP_PER_L1_INCLUDING_CASH","fee_bp":10,"sleeves":list(P.SLEEVES),"real_execution_authorized":False}
IDS=("ARTIFICIAL_SLEEVE_A","ARTIFICIAL_SLEEVE_B")
def need(ok,r):
 if not ok:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):
 b=C.canonical(x)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"READBACK")
 return sha(b)
def resolve(root):
 m,a,_,p,_,_,d,_=U.load(root,MANIFEST,CATALOG)
 need(len(a)==118 and len(d)==101 and len(p)==10 and sha(U.enc({k:v["content_hash"] for k,v in {**a,**d}.items()}))==MAP,"REFERENCE_MAP")
 refs={}
 for k,(h,role) in REFS.items():
  z=U.lookup(root,k,MANIFEST,CATALOG);x=z["asset"]
  need(x["asset_id"]==k and x["content_hash"]==h and x["reuse_scope"]==["research"] and x["real_execution_authorized"] is False,"REFERENCE_ID")
  refs[k]={"content_hash":h,"role":role}
 return refs
def input_rows():
 rows=[]
 for i,(m,k) in enumerate(zip(P.MONTHS,P.KNOWN)):
  sleeves=[]
  for j,ident in enumerate(IDS):
   target=[1-j,j] if i==0 else [j,1-j]
   status="UNKNOWN" if i==2 and j==1 else "MATURED_MATCH_FIXTURE"
   sleeves.append({"id":ident,"context":copy.deepcopy(CTX),"status":status,"known":k if status!="UNKNOWN" else None,"available":k if status!="UNKNOWN" else None,
     "risk_mix":[str(Q(v))+"/1" if Q(v).denominator==1 else str(Q(v)) for v in target] if status!="UNKNOWN" else None})
  rows.append({"month":m,"decision_known":k,"sleeves":sleeves})
 return rows
def rat(v):return f"{v.numerator}/{v.denominator}"
def compose(refs,rows):
 need(type(refs) is dict and set(refs)==set(REFS) and all(refs[k]=={"content_hash":h,"role":role} for k,(h,role) in REFS.items()),"KNOWLEDGE_ROLE")
 need(type(rows) is list and len(rows)==3,"ROWS")
 targets=[];audit=[];prior=None;prev=None
 for r,m,k in zip(rows,P.MONTHS,P.KNOWN):
  need(set(r)=={"month","decision_known","sleeves"} and r["month"]==m and r["decision_known"]==k and len(r["sleeves"])==2,"DECISION_CLOCK")
  contributions=[];dispositions=[]
  for s,ident in zip(r["sleeves"],IDS):
   need(set(s)=={"id","context","status","known","available","risk_mix"} and s["id"]==ident,"SLEEVE_ID")
   need(s["context"]==CTX,"CONTEXT_OR_UNIT_MISMATCH")
   if s["status"]=="UNKNOWN":
    need(s["known"] is None and s["available"] is None and s["risk_mix"] is None,"UNKNOWN_NOT_VALUE")
    contributions.append([Q(0),Q(0),Q(1,2)]);dispositions.append("UNASSIGNED_RESEARCH_BUDGET_RESIDUAL_CASH_NOT_LIVE_LIQUIDATION")
   else:
    need(s["status"]=="MATURED_MATCH_FIXTURE" and type(s["known"]) is int and type(s["available"]) is int and s["known"]<=s["available"]<=k,"MATCH_UNAVAILABLE")
    need(type(s["risk_mix"]) is list and len(s["risk_mix"])==2,"MIX_SHAPE")
    a,b=map(P.q,s["risk_mix"]);need(a+b==1,"SLEEVE_MIX")
    contributions.append([a/2,b/2,Q(0)]);dispositions.append("FIXED_ARTIFICIAL_MATCH_BUDGET")
  total=[sum(c[i] for c in contributions) for i in range(3)]
  need(sum(total)==1 and min(total)>=0,"PORTFOLIO_SIMPLEX")
  # Gross/net target movement are not trade/fill/fee measures. Same common budget,
  # instrument and unit only. Actual drift L1 comes from existing portfolio actual.
  if prior is None:g=n=None
  else:
   g=sum(abs(a-b) for x,y in zip(contributions,prior) for a,b in zip(x,y))
   n=sum(abs(a-b) for a,b in zip(total,prev));need(n<=g,"NET_TARGET_TRIANGLE")
  audit.append({"month":m,"dispositions":dispositions,"contributions":[list(map(rat,x)) for x in contributions],"aggregate_target":list(map(rat,total)),
    "gross_intended_target_l1":None if g is None else rat(g),"net_target_l1":None if n is None else rat(n),"opposing_target_movement":None if g is None else rat(g-n)})
  targets.append({"month":m,"known":k,"risk_weights":list(map(rat,total[:2]))});prior=contributions;prev=total
 exp={"policy":"DECLARED_RISK_WEIGHTS_RESIDUAL_CASH_V1","cadence":"MONTHLY","targets":targets};P.expression(exp)
 return {"scope":"FIXED_ARTIFICIAL_RESEARCH_COMPOSITION_ONLY","context":CTX,"knowledge":refs,"inputs":rows,"target_movement":audit,"expression":exp,"cost_semantics":"Target cancellation is not actual drift L1 or real fee saving; unknown budget unassigned only, not live inventory disposition"}
def refuse(fn):
 try:fn()
 except ValueError:return True
 return False
def cli(out,name,*args):
 r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli",*map(str,args)],capture_output=True,timeout=90,check=False)
 (out/(name+".stdout")).write_bytes(r.stdout);(out/(name+".stderr")).write_bytes(r.stderr);return r
def main(root,out):
 os.umask(0o077);out.mkdir(mode=0o700,exist_ok=False);checks=[];start=time.monotonic()
 def ck(k,v):need(v,k);checks.append(k)
 refs=resolve(root);rows=input_rows();lock=compose(refs,rows)
 bad=copy.deepcopy(refs);bad[list(REFS)[1]]["role"]="POSITIVE_SAVING"
 ck("WRONG_KNOWLEDGE_ROLE",refuse(lambda:compose(bad,rows)))
 bad=copy.deepcopy(rows);bad[1]["sleeves"][0]["context"]["fee_unit"]="BP_PER_SIDE"
 ck("MISMATCH_COST_UNIT",refuse(lambda:compose(refs,bad)))
 bad=copy.deepcopy(rows);bad[1]["sleeves"][0]["available"]=202002
 ck("FUTURE_MATCH",refuse(lambda:compose(refs,bad)))
 bad=copy.deepcopy(rows);bad[2]["sleeves"][1]["risk_mix"]=["0/1","1/1"]
 ck("UNKNOWN_NOT_TARGET",refuse(lambda:compose(refs,bad)))
 bad=copy.deepcopy(rows);bad[1]["sleeves"][1]["id"]=IDS[0]
 ck("DUPLICATE_SLEEVE",refuse(lambda:compose(refs,bad)))
 a=lock["target_movement"];ck("OPPOSING_TARGET_MOVEMENT",a[1]["gross_intended_target_l1"]=="2/1" and a[1]["net_target_l1"]=="0/1" and a[1]["opposing_target_movement"]=="2/1")
 ck("ZERO_CANCELLATION_NEGATIVE_CONTROL",a[2]["gross_intended_target_l1"]==a[2]["net_target_l1"]=="1/1" and a[2]["opposing_target_movement"]=="0/1")
 ck("UNKNOWN_RESIDUAL_BUDGET",a[2]["aggregate_target"]==["0/1","1/2","1/2"])
 # Fixed independent literal economics (actual portfolio drift after first balanced
 # return month: .55/.45; pooled return next month −.01). No separate books or fills.
 literal={"period1_target":["1/2","1/2","0/1"],"period2_target":["1/2","1/2","0/1"],"period3_target":["0/1","1/2","1/2"],"period2_actual_l1":"1/10","period2_fee_rate":"1/10000","period3_actual_l1":"1/1"}
 lock["independent_literal"]=literal;lh=save(out/"composition-lock.json",lock)
 runid="ket06-"+lh;raw=P.capture(lock["expression"],runid);s=C.parse(raw)
 ck("SPEC_BOUND",s.expression()==lock["expression"] and s.run_id==runid and B.dependency(s) is None)
 (out/"spec.json").write_bytes(raw)
 db=out/"tasks.sqlite";T.init(db);W.init(db);R.init(db)
 ck("GENERIC_REFUSES",refuse(lambda:T.submit(db,raw)))
 v=T.submit(db,raw,_captured_experiment=True);v2=T.submit(db,raw,_captured_experiment=True)
 ck("ADMISSION_ONCE",v["status"]=="ADMITTED" and v2["status"]=="ALREADY_ADMITTED" and v["task_key"]==v2["task_key"])
 save(out/"admission.json",{"admit":v,"repeat":v2,"composition_lock_sha256":lh})
 r=cli(out,"worker","worker-batch",db,"ket06-composition-worker","--max-tasks","1");ck("WORKER_EXIT",r.returncode==0 and r.stderr==b"")
 w=json.loads(r.stdout);ck("ONE_COMMIT",w["attempted"]==1 and w["outcomes"][0]["status"]=="COMMITTED" and w["outcomes"][0]["generation"]==1)
 f=T.inspect(db,v["task_key"]);receipt=f["receipt"];ck("VERIFIED_RECEIPT",f["state"]=="COMPLETED" and P.verified_receipt(s,receipt))
 x=receipt["result"]["rows"]
 ck("LITERAL_TARGETS",all(r["target"]==list(map(float,map(Q,literal[f"period{i+1}_target"]))) for i,r in enumerate(x)))
 ck("TARGET_ZERO_NOT_ACTUAL_COST_ZERO",abs(x[1]["l1_including_cash"]-float(Q(literal["period2_actual_l1"])))<1e-12 and abs(x[1]["fee_rate"]-float(Q(literal["period2_fee_rate"])))<1e-12)
 ck("UNKNOWN_ACTUAL_L1",abs(x[2]["l1_including_cash"]-float(Q(literal["period3_actual_l1"])))<1e-12)
 ck("REGISTRY_REFUSED",refuse(lambda:R.register(db,"KET06-composition",1,v["task_key"],1,1,2)))
 before=sha(db.read_bytes())
 def no_compute(*a,**kw):raise AssertionError("PRIMARY_REPLAY")
 P.actual=no_compute
 rep=W.run_claimed(db,v["task_key"],"ket06-composition-worker",1);ck("REPLAY_NO_PRIMARY",rep["status"]=="REPLAY" and rep["receipt"]==receipt)
 with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+z).fetchone()[0] for z in ("tasks","receipts","fixture_worker_claims","research_assets")]
 ck("COUNTS",counts==[1,1,1,0])
 z=cli(out,"status","runtime-status",db,"--ura-root",root,"--ura-manifest-sha256",MANIFEST,"--ura-topic-catalog-sha256",CATALOG);ck("CLI_STATUS",z.returncode==0)
 m=json.loads(z.stdout);ck("SEVEN_DOMAINS_NO_ESA",len(m["domains"])==7 and len(m["research_task_details"])==1 and not m["research_task_details"][0]["esa_granted"] and not m["research_task_details"][0]["decision_eligible"])
 ck("REOPEN_NO_CHANGE",sha(db.read_bytes())==before and B.run(db,"ket06-composition-worker",1)["attempted"]==0 and sha(db.read_bytes())==before)
 ck("LOCK_UNCHANGED",sha((out/"composition-lock.json").read_bytes())==lh)
 final={"status":"PASS_SCOPED_KET06_SYNTHETIC_TARGET_COMPOSITION","version":__version__,"checks":checks,"check_count":len(checks),"manifest_sha256":MANIFEST,"catalog_sha256":CATALOG,"composition_lock_sha256":lh,"spec_sha256":s.spec_sha256,"result_sha256":receipt["result_sha256"],"receipt":receipt,"task_counts":counts,"private_db_sha256":before,"elapsed_s":time.monotonic()-start,"scope":"Only fixed artificial allocation handoff, no real market model matching, independent evidence state, real trade, fill, netting benefits or live liquidation. Existing worker checks composed spec, not external knowledge lock.","new_scientific_results":0,"real_orders":0}
 h=save(out/"receipt.json",final);print(json.dumps({"status":final["status"],"checks":len(checks),"receipt_sha256":h}))
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("--reference",type=Path,required=True);a.add_argument("--output",type=Path,required=True);z=a.parse_args();main(z.reference,z.output)
