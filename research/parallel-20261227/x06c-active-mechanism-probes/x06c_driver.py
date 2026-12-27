"""X06c isolated-copy patch and private execution entry. Primary synthetic result stored separately; stdout aggregate only.
Place beside fixed active_probe.py; copy an existing
verified compatible 0.5.11.post1 runtime to ./portable-runtime before running prepare.
"""
from pathlib import Path
import argparse, hashlib, json, os, sys, time, math

ROOT=Path(__file__).resolve().parent
PKG=ROOT/"portable-runtime"/"src"/"df_fr_runtime"
PINS={"contract.py":"0392614284737101e24a002a58937e1f3e3de509628601d80aa241dc61322be4",
      "research_experiment.py":"c93db6a9addbf95ac87af7a00e68028b4a00781424972ba7f60613541e0324d9",
      "worker.py":"4c62babc21822f737d649bcd5473c199d73bf16e54afff10fee807771dbc04b5",
      "task_store.py":"665398bf8f4ea2022853a0c929c535cd15b7551f3ff68e9d2c0417fe5b85c364",
      "engine.py":"5c4d872d6783249b137a35924367c394bd72509bec23e98e498e95af58665740"}
BASE_PAIRS={(PINS["contract.py"],PINS["task_store.py"]):"fixed_research_branch",
            ("85c3d3d6a2696156eb79cce3c738a22f210dfaef853a589c85f16bc919b68473","b3551976f8d7c6d551fc1f4a15d7ad3ec09e649200f824e64cfcadcb17cc77c2"):"fixed_feedback_child_0.5.9"}
PROBE_SHA="8c05ed318a75ef2403652b38c4bfc501982d57a58c9f9358c202b7aefe71473e"
SCHEMA="df-fr/fixed-active-mechanism-probe-spec/v0.1"

class Hold(Exception): pass
def need(ok,why):
    if not ok:raise Hold(why)
def sh(raw):return hashlib.sha256(raw).hexdigest()
def dump(x):print(json.dumps(x,sort_keys=True,indent=2,allow_nan=False))
def pinned(path,h):
    need(path.is_file() and not path.is_symlink(),"INPUT_PATH_MISSING")
    b=path.read_bytes();need(sh(b)==h,"INPUT_PIN_MISMATCH");return b

def splice(s,a,b):
    need(s.count(a)==1,"PATCH_CONTEXT_MISMATCH")
    return s.replace(a,b,1)

def patch_contract(s):
    a="    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-synthetic-research-experiment-spec/v0.1':"
    b="    if type(obj) is dict and obj.get('schema')=='"+SCHEMA+"':\n        from .active_probe import parse_obj\n        return parse_obj(obj)\n"+a
    return splice(s,a,b)

def patch_research(s):
    a="def run(spec):\n    from .research_catalog"
    b="def run(spec):\n    from .active_probe import ProbeSpec,run as run_probe\n    if isinstance(spec,ProbeSpec):return run_probe(spec)\n    from .research_catalog"
    s=splice(s,a,b)
    a="def verified_receipt(spec,receipt):\n"
    b=a+"    from .active_probe import ProbeSpec,verified_receipt as verify_probe\n    if isinstance(spec,ProbeSpec):return verify_probe(spec,receipt)\n"
    return splice(s,a,b)

def new_bytes(raws):
    return {"contract.py":patch_contract(raws["contract.py"].decode()).encode(),
            "research_experiment.py":patch_research(raws["research_experiment.py"].decode()).encode()}

def exclusive(p,b):
    with p.open("xb") as f:f.write(b)

def prepare():
    need(PKG.is_dir() and PKG.resolve()==PKG,"ISOLATED_COPY_REQUIRED")
    need(not (PKG/"active_probe.py").exists(),"PATCH_ALREADY_PRESENT")
    raw={n:pinned(PKG/n,h) for n,h in PINS.items() if n not in ("contract.py","task_store.py")}
    for n in ("contract.py","task_store.py"):
        f=PKG/n;need(f.is_file() and not f.is_symlink(),"BASE_FILE_MISSING");raw[n]=f.read_bytes()
    base_pair=(sh(raw["contract.py"]),sh(raw["task_store.py"]))
    need(base_pair in BASE_PAIRS,"BASE_PAIR_PIN")
    module=pinned(ROOT/"active_probe.py",PROBE_SHA)
    patched=new_bytes(raw)
    for n,b in {**patched,"active_probe.py":module}.items():compile(b,n,"exec")
    # The directory name/path is fixed to a new isolated runtime copy.
    # All pins and all compilation pass before replacing the two copy-only files.
    for n,b in patched.items():
        temp=PKG/(n+".x06c-new")
        exclusive(temp,b);os.replace(temp,PKG/n)
    exclusive(PKG/"active_probe.py",module)
    print(json.dumps({"status":"PATCHED_ISOLATED_RUNTIME","checked_original_files":{n:sh(b) for n,b in raw.items()},"base_variant":BASE_PAIRS[base_pair],
                      "patched_files":{n:sh(b) for n,b in patched.items()},"probe_sha256":PROBE_SHA,
                      "raw_read":False,"real_orders":0},sort_keys=True))
    # Return patched pins for subsequent verify; caller preserves this receipt.

def imports():
    need(PKG.is_dir() and PKG.resolve()==PKG,"ISOLATED_COPY_REQUIRED")
    for n in ("worker.py","engine.py"):pinned(PKG/n,PINS[n])
    pinned(PKG/"active_probe.py",PROBE_SHA)
    # Prove the current two files are precisely the expected narrow patches by
    # reversing exact inserted text and checking the upstream SHA.
    c=(PKG/"contract.py").read_text()
    ins="    if type(obj) is dict and obj.get('schema')=='"+SCHEMA+"':\n        from .active_probe import parse_obj\n        return parse_obj(obj)\n"
    unpatched_c=sh(splice(c,ins,"").encode())
    ts=PKG/"task_store.py";need(ts.is_file() and not ts.is_symlink(),"BASE_STORE_MISSING")
    need((unpatched_c,sh(ts.read_bytes())) in BASE_PAIRS,"PATCHED_CONTRACT_STORE_PAIR_PIN")
    e=(PKG/"research_experiment.py").read_text()
    i1="    from .active_probe import ProbeSpec,run as run_probe\n    if isinstance(spec,ProbeSpec):return run_probe(spec)\n"
    i2="    from .active_probe import ProbeSpec,verified_receipt as verify_probe\n    if isinstance(spec,ProbeSpec):return verify_probe(spec,receipt)\n"
    need(sh(splice(splice(e,i1,""),i2,"").encode())==PINS["research_experiment.py"],"PATCHED_RESEARCH_PIN")
    sys.path.insert(0,str(PKG.parent))
    from df_fr_runtime import active_probe, task_store, worker, contract
    for m in (active_probe,task_store,worker,contract):
        need(Path(m.__file__).resolve().parent==PKG,"RUNTIME_IMPORT_ORIGIN")
    return active_probe,task_store,worker,contract

def controls(m,t,w,c):
    sigs,ids=m.geometry();L=len(sigs)
    u=m.weights((.7,.2,.1),ids,L);v=m.weights((.2,.7,.1),ids,L)
    p=[.1]*10
    vv,g1,g2=m.score_panel(p,sigs,u,v)
    for i in range(L):
        need(abs(g1[i]-m.explicit_gain(p,sigs,u,i))<1e-12,"COVARIANCE_CONTROL")
        need(abs(g2[i]-m.explicit_gain(p,sigs,v,i))<1e-12,"REVERSE_COVARIANCE_CONTROL")
    q=m.update(p,sigs[0],1);_,g1,g2=m.score_panel(q,sigs,u,v)
    for i in range(L):
        need(abs(g1[i]-m.explicit_gain(q,sigs,u,i))<1e-12,"POSTERIOR_COVARIANCE_CONTROL")
        need(abs(g2[i]-m.explicit_gain(q,sigs,v,i))<1e-12,"POSTERIOR_REVERSE_CONTROL")
    # Deterministic artificial toy labels, not primary DGP or audit.
    labels=[i%2 for i in range(125)]
    permutations=[list(range(125)) for _ in range(m.B)]
    for arm in range(4):
        post,count,ns=m.query_run(arm,sigs,ids,u,v,labels,permutations)
        need(abs(math.fsum(post)-1)<1e-12 and sum(count)==12 and ns>=1,"QUERY_CONTROL")
    payload=m.capture();spec=c.parse(payload)
    bad=json.loads(payload);bad["protocol_sha256"]="0"*64
    try:c.parse(c.canonical(bad))
    except ValueError:pass
    else:raise Hold("CONTROL_WRONG_PIN_NOT_REFUSED")
    # Pure fabricated arithmetic fixture only; no historical/synthetic primary DGP.
    row=[64.,.25,128,32.,128,32.,4,4,4,1,0]
    rows={world:[[list(row) for _ in range(4)] for _ in range(64)] for world in m.WORLD}
    fake={"summary":m.summarize(rows),"replica_rows":rows}
    need(m.check_result(fake),"RECEIPT_ARITHMETIC_CONTROL")
    bad=json.loads(c.canonical(fake));bad["summary"]["status"]="FALSIFIED_STATUS"
    need(not m.check_result(bad),"RECEIPT_TAMPER_CONTROL")
    control=ROOT/"synthetic-controls.sqlite"
    need(not control.exists(),"CONTROL_DB_EXISTS")
    t.init(control);w.init(control)
    try:t.submit(control,payload)
    except t.TaskError:pass
    else:raise Hold("GENERIC_ADMISSION_NOT_REFUSED")
    # No control task is committed using fabricated result.
    marker={"status":"SYNTHETIC_INVARIANT_AND_ADMISSION_CONTROLS_PASS","signature_count":L,
            "covariance_oracle_checks":4*L,"typed_distinct":9,"common_clone_points":75,
            "query_controls":4,"wrong_pin_refused":True,"receipt_tamper_refused":True,
            "generic_admission_refused":True,"primary_dgp_run":False,"real_orders":0}
    exclusive(ROOT/"synthetic-control-pass.json",json.dumps(marker,sort_keys=True).encode()+b"\n")
    return marker

def execute(m,t,w,c):
    db=ROOT/"x06c-private.sqlite"
    need(not db.exists(),"ACTUAL_DB_EXISTS_NO_REPEAT")
    mark=ROOT/"synthetic-control-pass.json"
    need(mark.is_file() and not mark.is_symlink(),"CONTROL_REQUIRED")
    ctl=json.loads(mark.read_bytes())
    need(ctl.get("status")=="SYNTHETIC_INVARIANT_AND_ADMISSION_CONTROLS_PASS" and
         ctl.get("primary_dgp_run") is False,"CONTROL_MARKER")
    payload=m.capture()
    t.init(db);w.init(db)
    admitted=t.submit(db,payload,_captured_experiment=True)
    need(admitted["state"]=="PENDING","ADMISSION_STATE")
    key=admitted["task_key"];claim=w.claim(db,key,"x06c-private-worker")
    before=time.perf_counter();cpu=time.process_time()
    got=w.run_claimed(db,key,"x06c-private-worker",claim["generation"])
    timing={"worker_run_claimed_elapsed_seconds":time.perf_counter()-before,
            "worker_run_claimed_cpu_seconds":time.process_time()-cpu,
            "includes_commit_and_bounded_receipt_arithmetic":True}
    need(got["status"]=="COMMITTED","ACTUAL_NOT_COMMITTED")
    receipt=got["receipt"]
    replay=w.run_claimed(db,key,"x06c-private-worker",claim["generation"])
    need(replay["status"]=="REPLAY" and replay["receipt"]==receipt,"REPLAY_MISMATCH")
    need(m.verified_receipt(c.parse(payload),receipt),"RECEIPT_CHECK")
    data=c.canonical(receipt)+b"\n"
    exclusive(ROOT/"full-synthetic-receipt.json",data)
    dump({"status":"ACTUAL_X06C_WORKER_COMMITTED","receipt_plan":{k:v for k,v in receipt.items() if k!="result"},
          "summary":receipt["result"]["summary"],"task_key":key,"generation":claim["generation"],
          "replay":"EXACT_STORED_RECEIPT_WITH_BOUNDED_AGGREGATE_VALIDATION_NO_PRIMARY_DGP_REPEAT",
          "actual_primary_dgp_count":1,"full_receipt_sha256":sh(data),"full_receipt_bytes":len(data),
          "canonical_receipt_sha256":c.digest(receipt),"timing_external_to_deterministic_result":timing,
          "raw_rows_exported":0,"real_orders":0})

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("action",choices=("prepare","control","execute"))
    a=p.parse_args()
    try:
        if a.action=="prepare":prepare()
        else:
            m,t,w,c=imports()
            if a.action=="control":dump(controls(m,t,w,c))
            else:execute(m,t,w,c)
    except Exception as exc:
        dump({"status":"HOLD","reason_type":type(exc).__name__,"real_orders":0,"raw_rows_exported":0})
        return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
