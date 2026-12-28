"""Verify one already completed FABER receipt only, never run a pending task."""
from pathlib import Path
import argparse,hashlib,json,sys
from df_fr_runtime import faber_fixed as e,contract as c,task_store as ts,worker as w,registry as reg,projection
def need(ok,reason):
    if not ok:raise ValueError(reason)
def main(a):
    db=Path(a.workdir)/"tasks.private.sqlite";admission=json.loads((Path(a.workdir)/"admission.json").read_bytes())
    key=admission["admission"]["task_key"];before=hashlib.sha256(db.read_bytes()).hexdigest()
    found=ts.inspect(db,key);status=w.status(db,key)
    need(found["state"]=="COMPLETED" and status["task_state"]=="COMPLETED" and status["claim"]["state"]=="COMMITTED","NOT_COMMITTED_NO_REPLAY")
    receipt=found["receipt"];need(receipt["scope"]==e.SCOPE and receipt["panel_sha256"]==admission["capture"]["panel_sha256"] and receipt["spec_sha256"]==admission["admission"]["spec_sha256"],"RECEIPT_BINDING")
    generation=status["claim"]["generation"]
    need(generation==1 and status["claim"]["worker_id"]==a.worker_id,"UNEXPECTED_CLAIM_IDENTITY")
    # Only a known committed task reaches this entry. run_claimed short-circuits to read-only REPLAY.
    replay=w.run_claimed(db,key,a.worker_id,generation)
    need(replay["status"]=="REPLAY" and replay["receipt"]==receipt,"REPLAY_MISMATCH")
    try:reg.register(db,"FABER-FIXED-RESEARCH",1,key,1,1,2)
    except reg.RegistryError as exc:need(str(exc)=="RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION","REGISTRY_REFUSAL_REASON")
    else:raise ValueError("REGISTRY_UNEXPECTED_ADMISSION")
    with ts._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
    need(counts==[1,1,1,0],"POST_MAIN_COUNTS")
    m=projection.project(db);details=m["research_task_details"]
    need(len(details)==1 and details[0]["classification"]==e.SCOPE and details[0]["receipt_status"]=="VERIFIED_LOCAL_RECEIPT" and details[0]["result_summary"]["status"]==receipt["result"]["status"],"PROJECTION_SCOPE")
    need(details[0]["esa_granted"] is False and details[0]["decision_eligible"] is False,"PROJECTION_NO_ESA")
    need(hashlib.sha256(db.read_bytes()).hexdigest()==before,"DB_CHANGED_AFTER_READBACK")
    out={"status":"VERIFIED_LOCAL_FABER_SCIENTIFIC_RECEIPT_ONLY","task_key":key,"receipt_sha256":c.digest(receipt),"generation":generation,"counts":counts,
         "db_sha256":before,"db_unchanged":True,"primary_compute_replay":False,"registry_admission":False,"real_orders":0,"result_sha256":receipt["result_sha256"],"receipt":receipt,"projection":m}
    print(json.dumps(out,sort_keys=True,allow_nan=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--workdir",required=True);p.add_argument("--worker-id",required=True)
    try:main(p.parse_args())
    except Exception as exc:
        message=str(exc);print(json.dumps({"status":"HOLD","reason":message if message.isascii() and message.replace("_","").isalnum() and message.upper()==message else type(exc).__name__,"real_orders":0},sort_keys=True));sys.exit(2)
