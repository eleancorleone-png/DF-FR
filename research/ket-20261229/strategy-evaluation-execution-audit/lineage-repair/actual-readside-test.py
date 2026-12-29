"""One bounded readback of archived synthetic evidence; no Worker or generator run."""
import argparse,base64,gzip,hashlib,json,os,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from df_fr_runtime import contract as C,typed_rank_contract as T,engine,research_projection as P
from df_fr_runtime import task_store as DB
from df_fr_runtime import __version__
p=argparse.ArgumentParser()
for k in ("root","encoded","post4"):p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args();os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def readpin(p,h):
 assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert sha(b)==h;return b
expected=json.loads(readpin(a.root/"source-map.json","a8f1a0e3635fb510cf63f24d77cc63510fd03b42049d7ee55f24b845933afb01"))["new"]
assert all(sha((a.root/"candidate"/n).read_bytes())==h for n,h in expected.items())
out=a.root/"actual-readside";out.mkdir(mode=0o700,exist_ok=False)
def save(n,x):
 b=C.canonical(x);p=out/n
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==b;return sha(b)
control="4a1208044e42e5080a0522c79295fbad22c07e2c3578fecbbfd8d0ccd44c6963"
raw=gzip.decompress(base64.b64decode(readpin(a.encoded,"53b14bde7be79d9b73383fc0fa2cba0e77bf945055be738b70f18a29bb9cdd31")))
assert sha(raw)=="50377a4fe725e51aeb60c4ada48d29d848dbeaa0e4b74ec8ff7531e00387f8a0"
r=json.loads(raw)["receipt"];before=C.digest(r)
assert before=="276b6693c51dcb0af6f6b713ffd267b48ec75709bdc53b1dfc4681a4e1c321a0" and C.digest(r["result"])=="f317c3adb8500488b45eebf7555076e78f35f9b9102d463bc7ce4dcf37b1110c"
spec=C.parse(T.freeze_prepare(control));assert type(spec) is T.TypedRankSpec and spec.spec_sha256=="9aaedbbc1170c44a23d970c68cf2ef5b3fc9efde3b5881447e7072fcebf99cd4" and DB.task_key(spec)=="108a985c9f5ec3e91820579142902f75a0a7e33b7af9bcf51267b45fc2d22292"
assert C.canonical(r)==C.canonical(T.wrap(spec,r["result"])),"OLD_RECEIPT_ENVELOPE"
# The existing receipt verification independently replays bounded synthetic
# oracle ledgers. It does not call Worker/DEAP generator, fast main or native.
original=T.expected_ledger;count={"ledger_verifications":0}
def observe(*args,**kwargs):
 count["ledger_verifications"]+=1;return original(*args,**kwargs)
with patch.object(T,"expected_ledger",side_effect=observe):
 assert engine.receipt_matches(spec,r),"EXISTING_RECEIPT_VERIFY"
assert C.digest(r)==before
summary=P.summary(spec,r)
post=json.loads(readpin(a.post4,"705eaa95a3a1192828335f7acd88a2bc4e9060766f976f03a29404dd102daa05"))
assert summary["funnel"]==post["stored_readonly_funnel"]
f=summary["funnel"];c=summary["independent_fast_label_coverage"]
assert c["status"]=="OBSERVED_VERIFIED_PARENT_FAST_LABEL_COVERAGE_ONLY" and c["eligible_scope"]=={"candidates":1,"complete_independent_fast_paths":1,"without_independent_fast_paths":0,"coverage":"COMPLETE"} and c["scored_scope"]=={"candidates":5,"complete_independent_fast_paths":1,"without_independent_fast_paths":4,"coverage":"PARTIAL"} and c["economic_opportunity"]=="UNKNOWN" and c["qualification"]=="NOT_EVALUATED" and c["new_scores"]==0
api={"status":"PASS_REAL_IMPORTED_SUMMARY_API_ON_VERIFIED_PUBLIC_SYNTHETIC_RECEIPT","spec_sha256":spec.spec_sha256,"receipt_sha256":before,"original_funnel_exact":True,"coverage":c,"bounded_existing_oracle_ledger_verifications":count["ledger_verifications"],"new_primary_scores":0,"worker_runs":0}
api_sha=save("api-receipt.json",api)
# Real CLI path uses ordinary new pending task admission. No fake completion.
db=out/"pending.sqlite"
def cli(*args):
 q=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli",*map(str,args)],capture_output=True,check=False,timeout=90)
 assert q.returncode==0 and not q.stderr,(q.returncode,q.stderr[:1000]);return json.loads(q.stdout)
cli("task-init",db);cli("worker-init",db)
admission=cli("typed-prepare-submit",db,"--control-sha256",control)
assert admission["status"]=="ADMITTED" and admission["state"]=="PENDING" and admission["spec_sha256"]==spec.spec_sha256
dbbefore=sha(db.read_bytes());model=cli("runtime-status",db)
assert sha(db.read_bytes())==dbbefore and len(model["domains"])==7
ks=next(x for x in model["domains"]["research"] if x["key"]=="typed-pressure-rank-receipts")
assert ks["value"]==0
rd=model["research_task_details"];assert len(rd)==1 and rd[0]["classification"]=="SYNTHETIC_TYPED_RANK_PREPARE_RESEARCH_ONLY" and rd[0]["state"]=="PENDING" and rd[0]["result_summary"]=={"status":"NO_COMPLETED_RECEIPT"} and rd[0]["esa_granted"] is False and rd[0]["decision_eligible"] is False
with DB._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+z).fetchone()[0] for z in ("tasks","receipts","fixture_worker_claims")]
assert counts==[1,0,0]
result={"status":"PASS_SCOPED_READSIDE_MERGE","version":__version__,"api_receipt_sha256":api_sha,"prior_receipt_sha256":before,"cli_pending":True,"cli_7_domains":True,"db_counts":counts,"db_sha_unchanged":True,"coverage":c,"bounded_existing_oracle_ledger_verifications":count["ledger_verifications"],"worker_runs":0,"primary_research_runs":0,"market_reads":0,"frozen_reads":0,"formal_qualification":0,"scope":"Real source-import summary after existing verifier on archived synthetic receipt plus actual CLI pending read-side; no synthesized COMPLETED database, no formal deployment."}
print(json.dumps({"result":result,"receipt_sha256":save("receipt.json",result)}))
