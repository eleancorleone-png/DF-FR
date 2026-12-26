"""Actual subprocess command/confirmation, safe checkpoints, direct output oracle."""
import concurrent.futures,hashlib,importlib.util,json,sqlite3,subprocess,sys,time,zipfile
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("controller",P/"checkpoint-audit-controller-v2.py");M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
dbpath=P/"control-v2-private.sqlite";assert not dbpath.exists()
db=M.connect(dbpath);children=[]
def snap(j):return M.status(db,j,"synthetic-owner","DF-FR")
def launch(j):
    p=subprocess.Popen([sys.executable,str(P/"checkpoint-audit-controller-v2.py"),str(dbpath),j],stdout=subprocess.PIPE,stderr=subprocess.PIPE);children.append(p);return p
def wait_state(j,state,min_cursor=0,limit=10):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        x=snap(j)
        if x["status"]==state and x["committed"]>=min_cursor:return x
        if x["status"] in {"FAILED","TERMINATED","COMPLETE"} and x["status"]!=state:raise AssertionError((j,x))
        time.sleep(.005)
    raise TimeoutError((j,state,snap(j)))
def wait_exit(p):
    out,err=p.communicate(timeout=10);assert p.returncode==0,(out[-100:],err[-500:])
    assert p.poll() is not None
def counts(j):
    return db.execute("select count(*),count(distinct idx) from outputs where job=?",(j,)).fetchone()
def outputs(j):
    return [(i,json.loads(v)) for i,v in db.execute("select idx,payload from outputs where job=? order by idx",(j,))]
def independent(template):
    if template=="synthetic-checkpoint":
        return [(i,{"sha":hashlib.sha256(bytes((17*i+7*k)&255 for k in range(16384))).hexdigest(),"bytes":16384}) for i in range(64)]
    with zipfile.ZipFile(P/"native-100-panel-completed-private.zip") as z:
        ns=sorted(n for n in z.namelist() if n.startswith("native-100-job-panel-private/") and n.endswith(".json"))
        out=[]
        for i,n in enumerate(ns):
            raw=z.read(n);x=json.loads(raw);r=x["result"];assert x["status"]=="AUDITED"
            out.append((i,{"sha":hashlib.sha256(raw).hexdigest(),"book":r["dense_book_count"],"orders":len(r["orders"]),"fills":len(r["fills"])}))
        return out
def hold_and_resume(j,template,concurrent):
    assert M.initialize(db,j,template) and not M.initialize(db,j,template)
    p=launch(j);x=wait_state(j,"RUNNING",3);v=x["version"]
    before=counts(j)
    if concurrent:
        def one(k):
            d=M.connect(dbpath)
            try:return k,M.command(d,j,"PAUSE",k,v)
            finally:d.close()
        with concurrent_futures_executor() as ex:
            outcomes=list(ex.map(one,["pause-race-a","pause-race-b"]))
        accepted=[(k,o) for k,o in outcomes if o["status"]=="REQUEST_ACCEPTED"];stale=[o for k,o in outcomes if o["status"]=="STALE_NO_CHANGE"]
        assert len(accepted)==len(stale)==1
        key,out=accepted[0]
        assert M.command(db,j,"PAUSE",key,v)==out
        assert M.command(db,j,"TERMINATE",key,v)=={"status":"COMMAND_CONFLICT"}
    else:
        out=M.command(db,j,"PAUSE",j+"-pause",v);assert out["status"]=="REQUEST_ACCEPTED"
    paused=wait_state(j,"PAUSED",3);wait_exit(p)
    c=counts(j);assert c==(paused["committed"],paused["committed"]);assert c[0]<paused["total"]
    time.sleep(.18);assert counts(j)==c and snap(j)==paused
    assert M.command(db,j,"RESUME",j+"-resume-wrong-version",paused["version"]-1)=={"status":"STALE_NO_CHANGE"}
    out=M.command(db,j,"RESUME",j+"-resume",paused["version"]);assert out["status"]=="REQUEST_ACCEPTED"
    p2=launch(j);assert p2.pid!=p.pid
    done=wait_state(j,"COMPLETE",paused["total"]);wait_exit(p2)
    direct=independent(template);actual=outputs(j);assert actual==direct
    assert counts(j)==(done["total"],done["total"])
    starts=db.execute("select cursor from events where job=? and event='WORKER_STARTED' order by seq",(j,)).fetchall()
    assert starts==[(0,),(paused["committed"],)]
    return {"job":j,"paused_after":paused["committed"],"paused_worker_exited":True,"no_output_after_pause":True,"resume_from_checkpoint_exact":True,"processes":2,"completed_chunks":done["total"],"duplicate_chunks":0,"direct_digest":hashlib.sha256(M.canon(actual).encode()).hexdigest(),"actual_native_aggregate":{k:sum(x[k] for _,x in actual) for k in ("book","orders","fills")} if template=="native-panel-audit" else None}
def concurrent_futures_executor():
    return concurrent.futures.ThreadPoolExecutor(max_workers=2)
try:
    synthetic=hold_and_resume("synthetic-pause","synthetic-checkpoint",True)
    actual=hold_and_resume("actual-panel-pause","native-panel-audit",False)
    assert actual["actual_native_aggregate"]=={"book":12080400,"orders":8087,"fills":19618}
    j="synthetic-stop";assert M.initialize(db,j,"synthetic-checkpoint")
    p=launch(j);r=wait_state(j,"RUNNING",3)
    assert M.command(db,j,"TERMINATE","term-active",r["version"])["status"]=="REQUEST_ACCEPTED"
    end=wait_state(j,"TERMINATED",3);wait_exit(p);c=counts(j)
    assert c==(end["committed"],end["committed"]) and c[0]<end["total"]
    time.sleep(.18);assert snap(j)==end and counts(j)==c
    assert M.command(db,j,"RESUME","resume-terminated",end["version"])=={"status":"STATE_NO_CHANGE"}
    stopped={"job":j,"stopped_after":end["committed"],"worker_exited":True,"no_output_after_termination":True,"resume_rejected":True}
    # Wrong caller/project and unknown job produce no writes or data.
    def db_snapshot():
        return [db.execute("select * from "+t+" order by 1,2").fetchall() for t in ("jobs","outputs","commands","events")]
    before=db_snapshot()
    assert M.status(db,"actual-panel-pause","other","DF-FR")=={"status":"DENIED_NO_DATA"}
    assert M.status(db,"actual-panel-pause","synthetic-owner","other")=={"status":"DENIED_NO_DATA"}
    assert M.command(db,j,"RESUME","wrong-subject",end["version"],subject="other")=={"status":"DENIED_NO_CHANGE"}
    assert M.command(db,j,"RESUME","wrong-project",end["version"],project="other")=={"status":"DENIED_NO_CHANGE"}
    assert M.command(db,"unknown","TERMINATE","unknown-job",0)=={"status":"DENIED_NO_CHANGE"}
    assert db_snapshot()==before
    db.close();db=M.connect(dbpath);assert db_snapshot()==before
    assert all(p.poll() is not None for p in children)
    r={"status":"L1_ACTUAL_M11_RUNNING_CHECKPOINT_CONTROL","synthetic_pause_resume":synthetic,"actual_existing_native_panel_audit":actual,"actual_running_termination":stopped,"actual_distinct_processes_started":len(children),"owned_processes_remaining":0,"duplicate_command_idempotent":True,"conflicting_reuse_rejected":True,"concurrent_pause_one_accepted_one_stale":True,"stale_resume_rejected":True,"wrong_identity_project_unknown_no_data_or_change":True,"reopen_exact":True,"real_orders":0,"raw_rows_public":0,"scope":"Actual local bounded worker subprocesses and SQLite atomic checkpoints; deliberate delay for control testing. Native panel is read-only verification of prior outputs, not new simulations. Local synthetic identity binding only, not real authenticated Owner access, private remote backend or mobile rendering. No formal M11 pass."}
    (P/"running-control-v2-summary.json").write_text(json.dumps(r,sort_keys=True,indent=2))
    print(json.dumps(r,sort_keys=True,indent=2))
finally:
    for p in children:
        if p.poll() is None:p.terminate();p.wait(timeout=5)
    db.close()
