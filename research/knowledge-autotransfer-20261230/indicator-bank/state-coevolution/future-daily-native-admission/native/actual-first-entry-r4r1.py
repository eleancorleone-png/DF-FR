"""Candidate first-live native preparation entry. NOT enabled in current build.
Only use on reviewed R4r1 native build after independent source/clock pins and actual source stage.
No fetch, no order, no caller paths/data, no stdout economic values.
"""
import os,sys,json,time,stat
from pathlib import Path
from df_fr_runtime import task_store,worker,batch_worker
from df_fr_runtime.contract import canonical,digest
from df_fr_runtime import daily_dynamic_prepare as family
import prepare,source_verifier_r4r1 as verifier
R=Path("/home/northstarlab/df-fr-daily-native-admission-20261230-private")
C=R/"actual-native-first-private"
def need(v,m):
 if not v:raise ValueError(m)
def clocks():return time.time_ns()//1000000,time.monotonic_ns()
def save(path,obj):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,"wb") as f:f.write(canonical(obj));f.flush();os.fsync(f.fileno())
 d=os.open(path.parent,os.O_DIRECTORY)
 try:os.fsync(d)
 finally:os.close(d)
 need(verifier.protected(path)==canonical(obj),"WRITE_READBACK")
def checkroot():
 s=C.lstat();need(stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.getuid(),"NATIVE_PRIVATE_ROOT")
def run():
 # Actual code mode and independent source authority first; no side effects when unapproved.
 need(family.MODE=="NATIVE_VERIFIED_FIRST_ONLY","NATIVE_BUILD_NOT_ENABLED")
 r,p,b=verifier.verify_actual_first();need(b["clock_state"] in ("ARRIVAL_ONLY_ABSOLUTE_HOLD","QUALIFIED_SAME_BOOT"),"ACTUAL_CLOCK_SCOPE")
 need(len(r["live"])==1,"FIRST_ONLY")
 if not C.exists():C.mkdir(mode=0o700)
 checkroot();db=C/"task.sqlite";plan=C/"prepared-task-key.private.json"
 if db.exists():
  # Never submit a second decision with changed timestamps to the same first-live slot.
  # Only resume already committed preparation. Pending/ambiguous execution needs independent review.
  info,_=verifier.obj(plan);need(info["source_receipt_sha256"]==p,"TASK_SOURCE_BIND")
  key=info["task_key"];st=task_store.inspect(db,key);need(st["state"]=="COMPLETED","PENDING_PREPARE_HOLD_NO_RETRY")
 else:
  need(not any(C.iterdir()),"AMBIGUOUS_NATIVE_ROOT")
  task_store.init(db);worker.init(db)
  w,m=clocks();v=family.obj(w,m);need(v["source_receipt_sha256"]==p,"TASK_SOURCE_BIND")
  sp=family.parse_obj(v);key=task_store.task_key(sp)
  save(plan,{"task_key":key,"source_receipt_sha256":p})
  a=task_store.submit(db,canonical(v),_captured_experiment=True);need(a["status"]=="ADMITTED","SOURCE_TASK_ADMIT")
  q=batch_worker.run(db,"native-daily-first",1);need(q["attempted"]==1 and q["outcomes"][0]["status"]=="COMMITTED","PREPARE_EXECUTION_HOLD")
  st=task_store.inspect(db,key);need(st["state"]=="COMPLETED","PREPARE_NOT_COMMITTED")
 # Read durable decision, then capture actual postcommit clock. Immutable witness file is single writer.
 pr=st["receipt"];checkpoint=pr["result"]
 witness_path=C/"postcommit-witness.private.json"
 if witness_path.exists():witness,_=verifier.obj(witness_path)
 else:
  w,m=clocks();witness={"status":"POST_DURABLE_PREPARE_READ","checkpoint_sha256":prepare.dig(checkpoint),"task_receipt_sha256":digest(pr),"witness_wall_ms":w,"witness_mono_ns":m}
  save(witness_path,witness)
 need(witness["task_receipt_sha256"]==digest(pr),"WITNESS_NATIVE_RECEIPT_BIND")
 final=prepare.finalize_checkpoint(checkpoint,witness);fpath=C/"finalized-reference-checkpoint.private.json"
 if fpath.exists():old,_=verifier.obj(fpath);need(old==final,"FINALIZED_STATE_MISMATCH")
 else:save(fpath,final)
 # First decision remains reference-only pending independently witnessed next live source.
 print(json.dumps({"status":"NATIVE_FIRST_REFERENCE_PREPARED_WITNESSED_PENDING_NEXT","locked":1,"closed_feedback":0,"real_orders":0,"market_values_output":0,"absolute_clock":"HOLD"},sort_keys=True))
if __name__=="__main__":
 os.umask(0o077)
 try:run()
 except Exception:
  print('HOLD_NATIVE_FIRST_REFERENCE_NO_RETRY');raise SystemExit(1) from None
