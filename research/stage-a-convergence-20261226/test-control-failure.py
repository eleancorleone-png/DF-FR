"""Actual source rejection and unexpected synthetic worker loss, no automatic restart."""
import importlib.util,json,shutil,subprocess,sys,time,sqlite3
from pathlib import Path
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("controller",P/"checkpoint-audit-controller-v2.py");M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
p=P/"failure-control-private.sqlite";assert not p.exists();db=M.connect(p)
job="synthetic-crash";assert M.initialize(db,job,"synthetic-checkpoint")
proc=subprocess.Popen([sys.executable,str(P/"checkpoint-audit-controller-v2.py"),str(p),job,"--synthetic-fail-after","3"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
proc.communicate(timeout=10);assert proc.returncode==71
r=M.status(db,job,"synthetic-owner","DF-FR");assert r["status"]=="RUNNING" and r["committed"]==3
assert not M.reconcile_owned_exit(db,"synthetic-pause",proc)
assert M.reconcile_owned_exit(db,job,proc) and not M.reconcile_owned_exit(db,job,proc)
r=M.status(db,job,"synthetic-owner","DF-FR");assert r["status"]=="UNKNOWN" and r["committed"]==3
assert M.command(db,job,"RESUME","unexpected-resume",r["version"])=={"status":"STATE_NO_CHANGE"}
assert db.execute("select count(*) from outputs where job=?",(job,)).fetchone()==(3,)
db.close();db=M.connect(p);assert M.status(db,job,"synthetic-owner","DF-FR")==r;db.close()
# A separate isolated wrong source fixture: never modify the authorized real source.
bad=P/"wrong-source-control";bad.mkdir(mode=0o700);shutil.copyfile(P/"checkpoint-audit-controller-v2.py",bad/"checkpoint-audit-controller-v2.py")
(bad/"native-100-panel-completed-private.zip").write_bytes(b"SYNTHETIC_WRONG_SOURCE_NOT_REAL_DATA")
q=bad/"bad-private.sqlite";b=M.connect(q);assert M.initialize(b,"actual-panel-pause","native-panel-audit");b.close()
proc2=subprocess.run([sys.executable,str(bad/"checkpoint-audit-controller-v2.py"),str(q),"actual-panel-pause"],capture_output=True,timeout=10)
assert proc2.returncode!=0
b=M.connect(q);a=M.status(b,"actual-panel-pause","synthetic-owner","DF-FR");assert a["status"]=="FAILED" and a["committed"]==0 and b.execute("select count(*) from outputs").fetchone()==(0,);b.close()
j={"status":"L1_ACTUAL_CONTROL_FAILURE_RECONCILIATION","actual_worker_exit_code":71,"prior_committed_chunks":3,"post_exit_state":"UNKNOWN","post_reopen_state_exact":True,"wrong_job_handle_rejected":True,"automatic_resume_rejected":True,"actual_wrong_source_rejected":True,"failed_source_committed_chunks":0,"owned_workers_remaining":0,"raw_rows_public":0,"real_orders":0,"scope":"Deliberate isolated synthetic crash after committed checkpoint and isolated synthetic wrong-source archive. Local supervisor bound to its actual subprocess; UNKNOWN is not completed/failed business state and no blind rerun. Not production owner authentication or remote UI."}
(P/"control-failure-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2));print(json.dumps(j,sort_keys=True,indent=2))
