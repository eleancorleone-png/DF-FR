import copy,hashlib,json,os,sqlite3,sys,time,resource
from pathlib import Path
from importlib.metadata import version
from df_fr_runtime import contract,task_store
import df_fr_runtime
import hma_profile as h
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise AssertionError(msg)
def main(root):
    start=time.monotonic();cpu=time.process_time()
    p=json.loads((root/"protocol.json").read_bytes());panel=p["panel"];profiles=p["profiles"];decision=p["decision_at"]
    pkg=Path(df_fr_runtime.__file__).parent
    def hashes():return {k:sha(pkg/k) for k in p["source_pins"]}
    require(version("df-fr-runtime")==p["runtime_version"] and hashes()==p["source_pins"],"RUNTIME_PIN")
    cases=[]
    def check(name,fn,expected):
        try:fn()
        except (contract.ContractError,task_store.TaskError) as e:out=str(e)
        else:out="PASS"
        require(out==expected,name+":"+out);cases.append({"id":name,"outcome":out})
    candidates=[h.compile_runspec(x,panel,decision) for x in profiles]
    require([len(x["runspec"]["rows"]) for x in candidates]==p["expected"]["rows"],"WINDOW_COUNTS")
    require([[r["value"] for r in x["runspec"]["rows"]] for x in candidates]==p["expected"]["values"],"ACTUAL_WINDOWS")
    schedules=[h.schedule(x,p["schedule_start"],p["schedule_end"]) for x in profiles]
    require([len(x) for x in schedules]==p["expected"]["schedule_counts"],"CADENCE")
    require(len({x["candidate_id"] for x in candidates})==len({x["spec_sha256"] for x in candidates})==2,"IDENTITY")
    cases.append({"id":"distinct_windows_cadence_identity","outcome":"PASS"})
    def invalid_row(field,val,index=4):
        q=copy.deepcopy(panel);q[index][field]=val;return q
    def invalid_profile(field,val):
        q=copy.deepcopy(profiles[0]);q[field]=val;return q
    check("late",lambda:h.compile_runspec(profiles[0],invalid_row("available_time","2025-01-01T06:00:01Z"),decision),"HMA_OBSERVATION_NOT_AVAILABLE")
    check("unknown",lambda:h.compile_runspec(profiles[0],invalid_row("available_time",None),decision),"HMA_UNKNOWN_AVAILABILITY")
    check("impossible_availability",lambda:h.compile_runspec(profiles[0],invalid_row("available_time","2025-01-01T03:59:59Z"),decision),"HMA_OBSERVATION_NOT_AVAILABLE")
    check("label",lambda:h.compile_runspec(profiles[0],invalid_row("role","LABEL_OFFLINE_ONLY"),decision),"HMA_LABEL_OR_ROLE_FORBIDDEN")
    check("future_offset",lambda:h.compile_runspec(invalid_profile("last_feature_offset_seconds",3600),panel,decision),"HMA_FUTURE_OR_UNSUPPORTED_FEATURE_OFFSET")
    check("future_profile_role",lambda:h.compile_runspec(invalid_profile("role","LABEL_OFFLINE_ONLY"),panel,decision),"HMA_SCOPE")
    check("nonintegral_window",lambda:h.compile_runspec(invalid_profile("lookback_seconds",7500),panel,decision),"HMA_GRID")
    check("off_decision_grid",lambda:h.compile_runspec(profiles[0],panel,"2025-01-01T06:00:01Z"),"HMA_DECISION_GRID")
    check("missing_observation",lambda:h.compile_runspec(profiles[0],panel[:4]+panel[5:],decision),"HMA_WINDOW_INCOMPLETE")
    check("duplicate",lambda:h.compile_runspec(profiles[0],panel+[panel[4]],decision),"HMA_OBSERVATION_GRID_OR_DUPLICATE")
    check("tampered_sidecar",lambda:h.verify_sidecar({**candidates[0],"profile_sha256":"0"*64},panel),"HMA_SIDECAR_MISMATCH")
    check("generic_extra_field",lambda:contract.parse(contract.canonical({**candidates[0]["runspec"],"profile":profiles[0]})),"RUNSPEC_FIELDS")
    future=invalid_row("value",100000,index=6)
    require(h.compile_runspec(profiles[0],future,decision)==candidates[0],"FUTURE_ROW_CHANGED_CAUSAL_ID")
    cases.append({"id":"future_at_decision_excluded","outcome":"PASS"})
    changed=h.compile_runspec(invalid_profile("label_horizon_seconds",10800),panel,decision)
    require(changed["runspec"]["rows"]==candidates[0]["runspec"]["rows"] and changed["candidate_id"]!=candidates[0]["candidate_id"] and changed["runspec"]["run_id"]!=candidates[0]["runspec"]["run_id"],"DECLARATION_BOUND_NOT_EXECUTED")
    cases.append({"id":"label_horizon_bound_without_execution","outcome":"PASS"})
    # Exclusive fresh SQLite. Only admission / re-open, no worker or fixture computation.
    db=root/"hma-control.sqlite";require(not db.exists(),"DB_ALREADY_EXISTS")
    task_store.init(db);admissions=[]
    for i,sc in enumerate(candidates):
        spec=h.verify_sidecar(sc,panel)
        side=root/("sidecar-"+str(i)+".json")
        with side.open("xb") as out:out.write(contract.canonical(sc));out.flush();os.fsync(out.fileno())
        back=json.loads(side.read_bytes());v=h.verify_sidecar(back,panel)
        require(spec==v,"SIDECAR_REOPEN");payload=contract.canonical(sc["runspec"])
        r=task_store.submit(db,payload);require(r["status"]=="ADMITTED" and r["state"]=="PENDING" and r["task_key"]==task_store.task_key(spec),"TASK_ADMISSION")
        repeat=task_store.submit(db,payload);require(repeat["status"]=="ALREADY_ADMITTED","TASK_REPEAT")
        admissions.append({"profile_sha256":sc["profile_sha256"],"candidate_id":sc["candidate_id"],"sidecar_sha256":sha(side),"run_id":spec.run_id,"admission":r,"repeat":repeat})
    altered=h.compile_runspec(profiles[0],invalid_row("value",999),decision)
    check("same_task_changed_source",lambda:task_store.submit(db,contract.canonical(altered["runspec"])),"TASK_SPEC_CONFLICT")
    dbsha=sha(db)
    for i,r in enumerate(admissions):
        key=r["admission"]["task_key"];found=task_store.inspect(db,key)
        require(found["state"]=="PENDING" and found["receipt"] is None and found["spec_sha256"]==candidates[i]["spec_sha256"],"TASK_REOPEN")
        r["reopen"]=found
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
        counts=[conn.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts")]
        require(counts==[p["expected"]["tasks"],p["expected"]["receipts"]],"STORE_COUNTS")
        for i,r in enumerate(admissions):
            key=r["admission"]["task_key"];payload=conn.execute("SELECT payload FROM tasks WHERE task_key=?",(key,)).fetchone()[0]
            require(payload==contract.canonical(candidates[i]["runspec"]),"PAYLOAD_REOPEN")
    require(sha(db)==dbsha and hashes()==p["source_pins"],"READBACK_OR_RUNTIME_CHANGED")
    cases.append({"id":"durable_reopen_unchanged","outcome":"PASS"})
    print(json.dumps({"status":"PASS_SCOPED_RESEARCH_PROFILE_ADMISSION_ONLY","runtime":version("df-fr-runtime"),"source_pins_after":hashes(),"controls":cases,"control_count":len(cases),"schedules":schedules,"row_count":[len(x["runspec"]["rows"]) for x in candidates],"admissions":admissions,"db_sha256":dbsha,"counts":{"tasks":counts[0],"receipts":counts[1],"worker_claims":0,"strategy_compute":0,"market_rows":0,"real_orders":0},"sidecar_scope":"EXTERNAL_PROFILE_REVERIFY_NOT_NATIVE_TASKSTORE_PROFILE_ADMISSION","scope":"SYNTHETIC_SCALAR_ONLY_DECLARATIONS_NO_ENGINE_OR_QUALIFICATION","runtime_source_unchanged":True,"db_readback_unchanged":True,"wall_s":time.monotonic()-start,"cpu_s":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))
if __name__=="__main__":main(Path(sys.argv[1]))
