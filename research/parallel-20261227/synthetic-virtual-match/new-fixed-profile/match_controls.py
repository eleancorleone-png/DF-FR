"""One bounded read-only control suite against fixed synthetic credential and DB."""
from pathlib import Path
import hashlib,json,shutil,sqlite3,subprocess,sys
from df_fr_runtime import match_fixture as F
P=sys.executable
MAIN=Path("main.sqlite")
READER=Path("fixed_match_reader.py")
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
cases=[]
def invoke(name,args,expected_status,reason=None,exit_code=0):
    q=subprocess.run([P,"-B",*map(str,args)],capture_output=True,check=False,timeout=30)
    assert q.returncode==exit_code,(name,q.returncode,q.stderr)
    x=json.loads(q.stdout)
    assert x["status"]==expected_status,(name,x)
    if reason is not None:assert x["reason"]==reason,(name,x)
    if "matched_fixture_count" in x:
        assert x["matched_fixture_count"]==(1 if expected_status=="MATCHED_SYNTHETIC_FIXTURE_ONLY" else 0)
        assert x["eligible_strategy_count"]==0 and x["esa_granted"] is False and x["real_execution_authorized"] is False and x["new_virtual_orders"]==x["real_orders"]==0
    cases.append({"case":name,"exit_code":q.returncode,"actual":x})
    return x
def match(name,db,epoch,expected,reason=None,context=None,reader=READER,exit_code=0):
    args=[reader,db,epoch]
    if context is not None:args+=["--context-json",json.dumps(context,separators=(",",":"))]
    return invoke(name,args,expected,reason,exit_code)
def official(name,db,epoch):
    r=invoke(name,["-m","df_fr_runtime.cli","registry-match",db,F.ASSET,F.VERSION,epoch,"esa"],"REFUSED_NO_EXECUTABLE_ESA")
    assert r["eligible_strategy_count"]==r["real_orders"]==0
    return r
def counts(db):
    with sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro",uri=True) as d:
        return {n:d.execute("SELECT count(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets","research_revocations")}
before=h(MAIN)
ok="MATCHED_SYNTHETIC_FIXTURE_ONLY";no="REFUSED_FIXTURE_ONLY"
first=match("positive at grant start",MAIN,5,ok)
assert first==match("reopen positive exact",MAIN,5,ok)
match("before known",MAIN,3,no,"NOT_AVAILABLE")
match("before effective",MAIN,4,no,"NOT_AVAILABLE")
match("exact exclusive expiry",MAIN,9,no,"EXPIRED")
for k,v in (("requested_use","esa"),("market_id","SYNTHETIC.OTHER"),("capital_quote",100001),("real_execution_authorized",True)):
    match("wrong "+k,MAIN,5,no,"WRONG_FIXTURE_CONTEXT_OR_USE",{**F.CONTEXT,k:v})
official("unchanged official ESA original",MAIN,5)
bad=Path("negative-pin");bad.mkdir();shutil.copyfile(READER,bad/READER.name)
c=json.loads(Path("artificial-credential.json").read_text());c["candidate"]="SUBSTITUTE_NOT_APPROVED"
(bad/"artificial-credential.json").write_text(json.dumps(c,sort_keys=True,separators=(",",":"))+"\n")
match("rehashed credential substitution pin refusal",MAIN,5,no,"CREDENTIAL_PIN",reader=bad/READER.name,exit_code=2)
corrupt=Path("negative-binding.sqlite");shutil.copyfile(MAIN,corrupt)
with sqlite3.connect(corrupt) as d:d.execute("UPDATE research_assets SET body_sha=?",("0"*64,))
match("wrong RKA binding in disposable copy",corrupt,5,no,"ASSET_EVIDENCE_MISMATCH")
revdb=Path("revoked-copy.sqlite");shutil.copyfile(MAIN,revdb)
pre=match("revocation copy historical before write",revdb,6,ok)
rev=invoke("existing registry revoke on copy",["-m","df_fr_runtime.cli","registry-revoke",revdb,F.ASSET,F.VERSION,7,6],"REVOCATION_RECORDED")
revsha=h(revdb)
assert pre==match("late-known historical epoch unchanged",revdb,6,ok)
match("actual synthetic revocation known boundary",revdb,7,no,"REVOKED")
official("official ESA revoked copy",revdb,7)
assert revsha==h(revdb)
assert first==match("original positive remains unaffected",MAIN,5,ok)
assert before==h(MAIN)
orig_counts=counts(MAIN);rev_counts=counts(revdb)
assert orig_counts=={"tasks":1,"receipts":1,"fixture_worker_claims":1,"research_assets":1,"research_revocations":0}
assert rev_counts=={**orig_counts,"research_revocations":1}
out={"status":"PASS_SCOPED_FIXED_ARTIFICIAL_VIRTUAL_MATCH_ONLY","cases":cases,"cases_passed":len(cases),"original_db_sha256_before":before,"original_db_sha256_after":h(MAIN),"revoked_copy_sha256_unchanged_after_read":revsha,"original_counts":orig_counts,"revoked_copy_counts":rev_counts,"actual_native_runs_in_controls":0,"new_virtual_orders":0,"real_orders":0,"eligible_strategy_count":0,"esa_granted":False,"real_execution_authorized":False,"scope":"Synthetic fixture only; logical epochs and hash integrity, not trusted time, authority or strategy qualification."}
Path("match-controls-actual.json").write_text(json.dumps(out,sort_keys=True,separators=(",",":"))+"\n")
print(json.dumps({"status":out["status"],"cases_passed":len(cases),"original_counts":orig_counts,"revoked_copy_counts":rev_counts},sort_keys=True))
