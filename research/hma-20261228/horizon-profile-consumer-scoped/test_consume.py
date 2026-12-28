import copy,hashlib,json,os,resource,sqlite3,sys,time
from pathlib import Path
from importlib.metadata import version
import df_fr_runtime as rt
from df_fr_runtime import task_store,worker,contract
import hma_profile as h
import hma_consumer as c

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,reason):
    if not ok:raise AssertionError(reason)
def save(root,name,obj):
    path=root/name
    with path.open("xb") as f:f.write(contract.canonical(obj));f.flush();os.fsync(f.fileno())
    return sha(path)
def run(root):
    start=time.monotonic();cpu=time.process_time()
    p=json.loads((root/"protocol.json").read_bytes());pkg=Path(rt.__file__).parent
    def pins():return {k:sha(pkg/k) for k in p["source_pins"]}
    require(version("df-fr-runtime")==p["runtime_version"] and pins()==p["source_pins"] and sha(root/"hma_profile.py")==p["reused_profile_sha256"],"SOURCE_PINS")
    panel=p["feature_panel"];d=p["decision_at"];expected=p["expected"];checks=[]
    def reject(name,fn,reason):
        try:fn()
        except (contract.ContractError,task_store.TaskError,worker.WorkerError) as e:got=str(e)
        else:got="UNEXPECTED_ACCEPT"
        require(got==reason,name+":"+got);checks.append({"control":name,"status":got})
    def success(name):checks.append({"control":name,"status":"PASS"})
    sc=[h.compile_runspec(v,panel,d) for v in p["profiles"]]
    require([x["source_sha256"] for x in sc]==expected["selected_source_sha256"] and [[r["value"] for r in x["runspec"]["rows"]] for x in sc]==expected["rows"],"WINDOW_SOURCE_ORACLE")
    require(len({x["candidate_id"] for x in sc})==2,"DISTINCT_PROFILE")
    sidepins=[save(root,"sidecar-"+str(i)+".json",x) for i,x in enumerate(sc)]
    sc=[json.loads((root/("sidecar-"+str(i)+".json")).read_bytes()) for i in range(2)]
    require([contract.digest(x) for x in sc]==sidepins,"SIDECAR_REOPEN")
    success("two_profile_windows_and_sources")
    db=root/"hma-consume.sqlite";require(not db.exists(),"DB_EXISTS")
    task_store.init(db);worker.init(db);actual=[]
    for i,x in enumerate(sc):
        spec=h.verify_sidecar(x,panel);r=task_store.submit(db,contract.canonical(x["runspec"]))
        require(r["status"]=="ADMITTED" and r["state"]=="PENDING" and r["spec_sha256"]==spec.spec_sha256,"ADMISSION")
        actual.append({"admission":r,"sidecar_sha256":sidepins[i]})
    reject("wrong_source_before_claim",lambda:c.verify_task(db,sc[0],panel,sidepins[0],"0"*64),"HMA_SOURCE_PIN")
    reject("wrong_sidecar_before_claim",lambda:c.verify_task(db,sc[0],panel,"0"*64,expected["selected_source_sha256"][0]),"HMA_SIDECAR_PIN")
    reject("pending_receipt_not_consumable",lambda:c.consume(db,sc[0],panel,sidepins[0],expected["selected_source_sha256"][0]),"HMA_NO_COMMITTED_RECEIPT")
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
        require(conn.execute("SELECT COUNT(*) FROM fixture_worker_claims").fetchone()[0]==0,"NEGATIVE_CONTROL_CLAIMED")
    success("no_claim_on_rejected_controls")
    for i,x in enumerate(sc):
        spec,key,found=c.verify_task(db,x,panel,sidepins[i],expected["selected_source_sha256"][i])
        claim=worker.claim(db,key,"HMA_SCOPE_WORKER")
        require(claim["status"]=="CLAIMED" and claim["generation"]==1 and claim["spec_sha256"]==spec.spec_sha256,"WORKER_CLAIM")
        r=worker.run_claimed(db,key,"HMA_SCOPE_WORKER",1)
        require(r["status"]=="COMMITTED","WORKER_COMMIT")
        e=c.consume(db,x,panel,sidepins[i],expected["selected_source_sha256"][i])
        require(e["mean_exact"]==expected["mean_exact"][i] and e["receipt_sha256"]==contract.digest(r["receipt"]),"MEAN_ORACLE")
        actual[i].update(claim=claim,committed=r,evidence=e)
    success("exact_two_worker_receipts_consumed")
    # Input labels deliberately not passed to feature compiler / worker. Fixed label panel read here, after both commits.
    labels=p["label_panel"];pin=p["label_source_sha256"]
    require(contract.digest(labels)==pin,"LABEL_SOURCE_ORACLE")
    before=sha(db)
    def args(i,cut,labs=labels,lpin=pin):
        return (db,sc[i],panel,sidepins[i],expected["selected_source_sha256"][i],labs,lpin,cut)
    reject("before_target",lambda:c.evaluate_mature_label(*args(0,"2025-02-01T07:59:59Z")),"HMA_LABEL_TARGET_NOT_MATURE")
    reject("target_not_available",lambda:c.evaluate_mature_label(*args(0,"2025-02-01T08:00:00Z")),"HMA_LABEL_NOT_AVAILABLE")
    reject("other_horizon_not_mature",lambda:c.evaluate_mature_label(*args(1,"2025-02-01T08:02:00Z")),"HMA_LABEL_TARGET_NOT_MATURE")
    reject("wrong_label_hash",lambda:c.evaluate_mature_label(*args(0,p["mature_evaluation_times"][0],labels,"0"*64)),"HMA_LABEL_SOURCE_PIN")
    wrong=copy.deepcopy(labels);wrong[0]["role"]="FEATURE_ONLY"
    reject("wrong_label_role",lambda:c.evaluate_mature_label(*args(0,p["mature_evaluation_times"][0],wrong,contract.digest(wrong))),"HMA_LABEL_ROLE")
    unknown=copy.deepcopy(labels);unknown[0]["available_time"]=None
    reject("unknown_label_availability",lambda:c.evaluate_mature_label(*args(0,p["mature_evaluation_times"][0],unknown,contract.digest(unknown))),"HMA_LABEL_UNKNOWN_AVAILABILITY")
    badpanel=copy.deepcopy(panel);badpanel[4]["value"]=999
    reject("changed_feature_source",lambda:c.consume(db,sc[0],badpanel,sidepins[0],expected["selected_source_sha256"][0]),"HMA_SIDECAR_MISMATCH")
    maturity=[]
    for i,x in enumerate(sc):
        e=c.evaluate_mature_label(*args(i,p["mature_evaluation_times"][i]))
        require(e["label_target_at"]==expected["label_target"][i] and e["absolute_error_exact"]==expected["abs_error"][i],"LABEL_ERROR_ORACLE")
        maturity.append(e)
        key=actual[i]["admission"]["task_key"]
        replay=worker.run_claimed(db,key,"HMA_SCOPE_WORKER",1)
        require(replay["status"]=="REPLAY" and replay["receipt"]==actual[i]["committed"]["receipt"],"REPLAY_RECEIPT")
        reopened=task_store.inspect(db,key)
        require(reopened["receipt"]==replay["receipt"] and reopened["state"]=="COMPLETED","REOPEN")
        repeat=task_store.submit(db,contract.canonical(x["runspec"]))
        require(repeat["status"]=="ALREADY_ADMITTED" and repeat["state"]=="COMPLETED","REPEAT")
        actual[i].update(replay=replay,reopen=reopened,repeat=repeat)
    success("label_maturity_and_exact_error_oracles")
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
        counts=[conn.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims")]
        require(counts==[expected[k] for k in ("completed","receipts","claims")],"COUNTS")
        require(conn.execute("SELECT DISTINCT state FROM tasks").fetchall()==[("COMPLETED",)],"TASK_STATES")
        require(conn.execute("SELECT DISTINCT generation,claim_state FROM fixture_worker_claims").fetchall()==[(1,"COMMITTED")],"CLAIMS")
    require(sha(db)==before and pins()==p["source_pins"],"READBACK_OR_PINS")
    success("worker_replay_reopen_same_db_and_source_hashes")
    print(json.dumps({"status":"PASS_SCOPED_HMA_RECEIPT_CONSUMER_AND_MATURE_LABEL_ONLY","runtime_version":version("df-fr-runtime"),"source_pins_after":pins(),"actual":actual,
        "evaluation":maturity,"controls":checks,"control_count":len(checks),"db_sha256_readback":before,"db_unchanged_on_readback_replay":True,
        "counts":{"completed":counts[0],"receipts":counts[1],"claims":counts[2],"new_worker_computations":2,"strategy_compute":0,"real_orders":0,"market_rows":0},
        "label_not_native_worker_receipt":True,"label_data_used_only_postcommit":True,"no_holding_mark_execution":True,"qualification":"NOT_EVALUATED",
        "wall_s":time.monotonic()-start,"cpu_s":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]))
