"""Unified fixed two-family registration for a fresh isolated post1 copy.

Only exact pinned modules and 3 narrowly patched sources. Existing TaskStore,
worker, receipt semantics and legacy dependency checks are retained.
"""
import argparse,hashlib,json,os,stat,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PKG=ROOT/"portable-runtime"/"src"/"df_fr_runtime"
BASE={
 "contract.py":"85c3d3d6a2696156eb79cce3c738a22f210dfaef853a589c85f16bc919b68473",
 "research_experiment.py":"c93db6a9addbf95ac87af7a00e68028b4a00781424972ba7f60613541e0324d9",
 "batch_worker.py":"a0b1fbd60277e62899c6935e993e528ce028a772592fd67cf2049c83aaa9205a",
 "worker.py":"4c62babc21822f737d649bcd5473c199d73bf16e54afff10fee807771dbc04b5",
 "task_store.py":"b3551976f8d7c6d551fc1f4a15d7ad3ec09e649200f824e64cfcadcb17cc77c2",
 "engine.py":"5c4d872d6783249b137a35924367c394bd72509bec23e98e498e95af58665740"}
MODULES={
 "active_probe.py":"8c05ed318a75ef2403652b38c4bfc501982d57a58c9f9358c202b7aefe71473e",
 "reference_donor.py":"e701d55de4d156b988e508c57ae6cbd3be17867ea03fa1048c0f81c6766445b4"}
DB_PINS={
 "X06c":{"filename":"x06c-private.sqlite","sha256":"39fb3b8f0f0ef0b4f461a56739f213e20d12feaab647fbd0543e4bb9d3ccf24d","task_key":"2dd86503c464afdd9955df75fac853df79945e1403b813d1d73106cd3b3a5409",
 "receipt_sha256":"00064de0a7f70fd14e431c2f4bc26ba2c85c6bc8275c751b725980a2799cd9e1","result_sha256":"68ffe04120ef92b1745b7464963d0470671ede6bd84186d1a6a95d0cf79dd224"},
 "X07b":{"filename":"x07b-private.sqlite","sha256":"5be838c2a7e0ff1e7b96fa9b030fbd60a80c54e5c31654f8646cb797cfdc4dda","task_key":"9966ae5f1defc0e3d8d63ec7ab36b556c009be1ac411f7c8cc36975fd228809d",
 "receipt_sha256":"67b3c93950f46b6550261bd0642018a71f74f0278c8398019a937f78c3a2ccde","result_sha256":"4b1be87334e71251ecd9c164bed726f8b0a616f6acb73d755c81ec1f7e3da88b"}}
class Hold(Exception):pass
def need(ok,reason):
    if not ok:raise Hold(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(p,h):
    need(p.is_file() and not p.is_symlink(),"PIN_FILE_REQUIRED")
    b=p.read_bytes();need(sha(b)==h,"SOURCE_OR_DB_PIN_MISMATCH");return b
def splice(s,a,b):
    need(s.count(a)==1,"PATCH_CONTEXT_MISMATCH")
    return s.replace(a,b,1)

CONTRACT_INSERT="""    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-active-mechanism-probe-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('active_probe.py')
        from .active_probe import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-reference-donor-selection-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('reference_donor.py')
        from .reference_donor import parse_obj
        return parse_obj(obj)
"""
GUARD='''# Additional sealed, previously executed research-only families. No generic loader.
_FIXED_ADDED_FAMILIES = {"active_probe.py":"8c05ed318a75ef2403652b38c4bfc501982d57a58c9f9358c202b7aefe71473e",
                         "reference_donor.py":"e701d55de4d156b988e508c57ae6cbd3be17867ea03fa1048c0f81c6766445b4"}

def _verify_fixed_added_family(filename):
    need(filename in _FIXED_ADDED_FAMILIES,"ADDED_FAMILY_NOT_ALLOWED")
    p=Path(__file__).resolve().parent/filename
    need(p.is_file() and not p.is_symlink(),"ADDED_FAMILY_FILE")
    with p.open("rb") as f:raw=f.read(65537)
    need(len(raw)<=65536 and sha256(raw).hexdigest()==_FIXED_ADDED_FAMILIES[filename],"ADDED_FAMILY_PIN")

'''
RUN_INSERT='''    if type(spec).__module__==__package__+".active_probe":
        _verify_fixed_added_family("active_probe.py")
        from .active_probe import ProbeSpec,run as run_probe
        need(type(spec) is ProbeSpec,"ADDED_FAMILY_SPEC")
        return run_probe(spec)
    if type(spec).__module__==__package__+".reference_donor":
        _verify_fixed_added_family("reference_donor.py")
        from .reference_donor import DonorSpec,run as run_donor
        need(type(spec) is DonorSpec,"ADDED_FAMILY_SPEC")
        return run_donor(spec)
'''
VERIFY_INSERT='''    if type(spec).__module__==__package__+".active_probe":
        try:
            _verify_fixed_added_family("active_probe.py")
            from .active_probe import ProbeSpec,verified_receipt as verify_probe
            return type(spec) is ProbeSpec and verify_probe(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__==__package__+".reference_donor":
        try:
            _verify_fixed_added_family("reference_donor.py")
            from .reference_donor import DonorSpec,verified_receipt as verify_donor
            return type(spec) is DonorSpec and verify_donor(spec,receipt)
        except (ValueError,OSError):return False
'''
BATCH_INSERT='''    if type(spec).__module__==__package__+".active_probe":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("active_probe.py")
            from .active_probe import ProbeSpec
            if type(spec) is ProbeSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    if type(spec).__module__==__package__+".reference_donor":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("reference_donor.py")
            from .reference_donor import DonorSpec
            if type(spec) is DonorSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
'''
def make_patch(raw):
    c=raw["contract.py"].decode()
    a="    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-synthetic-research-experiment-spec/v0.1':"
    c=splice(c,a,CONTRACT_INSERT+a)
    e=raw["research_experiment.py"].decode()
    a="def run(spec):\n";e=splice(e,a,GUARD+a+RUN_INSERT)
    a="def verified_receipt(spec,receipt):\n";e=splice(e,a,a+VERIFY_INSERT)
    b=raw["batch_worker.py"].decode()
    a="def dependency(spec):\n";b=splice(b,a,a+BATCH_INSERT)
    return {"contract.py":c.encode(),"research_experiment.py":e.encode(),"batch_worker.py":b.encode()}
def unpatch(patched):
    c=splice(patched["contract.py"].decode(),CONTRACT_INSERT,"")
    e=patched["research_experiment.py"].decode()
    for insert in (GUARD,RUN_INSERT,VERIFY_INSERT):e=splice(e,insert,"")
    b=splice(patched["batch_worker.py"].decode(),BATCH_INSERT,"")
    return {"contract.py":c.encode(),"research_experiment.py":e.encode(),"batch_worker.py":b.encode()}
def exclusive(p,b):
    with p.open("xb") as f:f.write(b)
def prepare():
    need(PKG.is_dir() and PKG.resolve()==PKG,"NEW_ISOLATED_COPY_REQUIRED")
    need(all(not (PKG/n).exists() for n in MODULES),"NEW_FAMILY_ALREADY_PRESENT")
    raw={n:pinned(PKG/n,h) for n,h in BASE.items()}
    sources={n:pinned(ROOT/n,h) for n,h in MODULES.items()}
    patched=make_patch(raw)
    need(all(unpatch(patched)[n]==raw[n] for n in patched),"PATCH_NOT_REVERSIBLE")
    for n,b in {**patched,**sources}.items():compile(b,n,"exec")
    # Existing production runtime is not targeted: only this explicit fresh copy.
    for n,b in patched.items():
        temp=PKG/(n+".unified-new");exclusive(temp,b);os.replace(temp,PKG/n)
    for n,b in sources.items():exclusive(PKG/n,b)
    return {"status":"PASS_SCOPED_UNIFIED_COPY_PREPARED","original_source_sha256":BASE,
            "patched_source_sha256":{n:sha(b) for n,b in patched.items()},"fixed_family_sha256":MODULES,
            "primary_DGP_runs":0,"real_orders":0}
def imports():
    need(PKG.is_dir() and PKG.resolve()==PKG,"ISOLATED_COPY_REQUIRED")
    for n in ("worker.py","task_store.py","engine.py"):pinned(PKG/n,BASE[n])
    for n,h in MODULES.items():pinned(PKG/n,h)
    patched={n:(PKG/n).read_bytes() for n in ("contract.py","research_experiment.py","batch_worker.py")}
    orig=unpatch(patched)
    need(all(sha(b)==BASE[n] for n,b in orig.items()) and make_patch(orig)==patched,"PATCHED_SOURCE_MISMATCH")
    sys.path.insert(0,str(PKG.parent))
    from df_fr_runtime import contract,research_experiment,batch_worker,task_store,worker,active_probe,reference_donor
    modules=(contract,research_experiment,batch_worker,task_store,worker,active_probe,reference_donor)
    need(all(Path(m.__file__).resolve().parent==PKG for m in modules),"RUNTIME_IMPORT_ORIGIN")
    return modules

def controls(c,re,b,t,w,p,d):
    toy=[{"year":y,"asset":a,"distances":[[.1+i*.1,.4-i*.1,.4-i*.1,.1+i*.1] for i in range(4)]}
         for y,a in d.KEYS]
    pc=p.capture();dc=d.capture(toy)
    ps=c.parse(pc);ds=c.parse(dc)
    need(type(ps) is p.ProbeSpec and type(ds) is d.DonorSpec,"TYPED_PARSE")
    need(b.dependency(ps) is None and b.dependency(ds) is None,"STDLIB_DEPENDENCY")
    # Existing NumPy-dependent fixed family must continue to require its
    # actual installed version; do not replace metadata or mock availability.
    old=re.parse_obj(re.APPROVED)
    try:actual=b.version("numpy")
    except b.PackageNotFoundError:actual=None
    expected=None if actual=="2.3.5" else "numpy:NOT_INSTALLED" if actual is None else "numpy:VERSION_MISMATCH"
    need(b.dependency(old)==expected,"LEGACY_NUMPY_DEPENDENCY_CHANGED")
    # Refuse arbitrary schema and both changed code/protocol pins.
    checks=[]
    for payload,key in ((pc,"implementation_sha256"),(dc,"protocol_sha256"),(pc,"schema")):
        o=json.loads(payload);o[key]="unknown-schema" if key=="schema" else "0"*64
        try:c.parse(c.canonical(o))
        except ValueError:checks.append(key)
        else:raise Hold("BAD_ADMISSION_NOT_REFUSED")
    try:re._verify_fixed_added_family("unapproved.py")
    except ValueError:checks.append("unapproved_family")
    else:raise Hold("UNKNOWN_FAMILY_NOT_REFUSED")
    target=ROOT/"unified-controls.sqlite"
    need(not target.exists(),"CONTROL_DB_EXISTS")
    t.init(target);w.init(target)
    for payload in (pc,dc):
        try:t.submit(target,payload)
        except t.TaskError:checks.append("generic_submit")
        else:raise Hold("GENERIC_ADMISSION_NOT_REFUSED")
    # Both valid captured specs can coexist as PENDING in one isolated toy DB,
    # and duplicate submission is read-only/idempotent; never run either DGP.
    p1=t.submit(target,pc,_captured_experiment=True)
    d1=t.submit(target,dc,_captured_experiment=True)
    need(p1["task_key"]!=d1["task_key"] and p1["state"]==d1["state"]=="PENDING","COEXIST_ADMISSION")
    p2=t.submit(target,pc,_captured_experiment=True);d2=t.submit(target,dc,_captured_experiment=True)
    need(p2["status"]==d2["status"]=="ALREADY_ADMITTED","DUPLICATE_ADMISSION")
    with t._open(target,"ro") as db:
        n=db.execute("SELECT COUNT(*) FROM tasks WHERE state='PENDING'").fetchone()[0]
        nr=db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        nc=db.execute("SELECT COUNT(*) FROM fixture_worker_claims").fetchone()[0]
    need((n,nr,nc)==(2,0,0),"CONTROL_NO_EXECUTION")
    return {"status":"PASS_SCOPED_TYPED_COEXISTENCE_CONTROLS","stdlib_family_count":2,
            "legacy_numpy_version":actual,"legacy_dependency_disposition":expected,"negative_checks":checks,
            "pending_toy_tasks":2,"toy_receipts":0,"toy_claims":0,"duplicate_admission":"IDEMPOTENT",
            "primary_DGP_runs":0,"real_orders":0}

def verify_one(path,label,c,re,b,t,w,p,d):
    pin=DB_PINS[label]
    need(path.name==pin["filename"] and path.is_file() and not path.is_symlink(),"EXACT_DB_FILENAME")
    need(stat.S_IMODE(path.stat().st_mode)==0o600 and stat.S_IMODE(path.parent.stat().st_mode)==0o700,"PRIVATE_DB_MODE")
    path=path.resolve()
    side=lambda:[s for s in ("-wal","-shm","-journal") if Path(str(path)+s).exists()]
    need(not side(),"ORIGINAL_DB_SIDECAR_PRESENT")
    before=sha(pinned(path,pin["sha256"]))
    with t._open(path,"ro") as db:
        db.execute("BEGIN")
        integrity=db.execute("PRAGMA integrity_check").fetchall()
        foreign=db.execute("PRAGMA foreign_key_check").fetchall()
        n=db.execute("SELECT COUNT(*) FROM tasks WHERE state='COMPLETED'").fetchone()[0]
        total=db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        nr=db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        nc=db.execute("SELECT COUNT(*) FROM fixture_worker_claims WHERE claim_state='COMMITTED'").fetchone()[0]
        need(integrity==[("ok",)] and not foreign and (total,n,nr,nc)==(1,1,1,1),"DB_INTEGRITY_OR_COUNT")
        spec,state,receipt=t._load(db,pin["task_key"])
        # _load already verifies canonical bytes and bounded arithmetic; no worker.run.
        typ=p.ProbeSpec if label=="X06c" else d.DonorSpec
        need(type(spec) is typ and state=="COMPLETED","STORED_TYPED_SPEC")
        need(c.digest(receipt)==pin["receipt_sha256"] and receipt["result_sha256"]==pin["result_sha256"],"STORED_RECEIPT_PIN")
        need(b.dependency(spec) is None,"STORED_STDLIB_DEPENDENCY")
        need(receipt["branch"]=="B" and receipt["esa_granted"] is False and receipt["real_orders"]==0 and receipt["real_execution_authorized"] is False,"STORED_SCOPE")
    after=sha(pinned(path,pin["sha256"]))
    need(before==after and not side(),"ORIGINAL_DB_CHANGED")
    return {"label":label,"type":typ.__name__,"database_sha256":after,"database_unchanged":True,
            "integrity":"ok","foreign_key_errors":0,"completed_tasks":1,"receipts":1,"committed_claims":1,
            "task_key":pin["task_key"],"receipt_sha256":pin["receipt_sha256"],"result_sha256":pin["result_sha256"],
            "dependency":"STDLIB_NO_NUMPY_REQUIREMENT","bounded_receipt_arithmetic_verified":True,
            "worker_run_called":False,"primary_DGP_runs":0,"raw_rows_exported":0,"real_orders":0}
def verify(args,c,re,b,t,w,p,d):
    need(args.x06c_db is not None and args.x07b_db is not None,"TWO_EXACT_DB_ARGUMENTS_REQUIRED")
    need(args.x06c_db.resolve()!=args.x07b_db.resolve(),"DB_PATHS_MUST_DIFFER")
    x=verify_one(args.x06c_db,"X06c",c,re,b,t,w,p,d)
    y=verify_one(args.x07b_db,"X07b",c,re,b,t,w,p,d)
    return {"status":"PASS_SCOPED_UNIFIED_EXISTING_RECEIPT_COMPATIBILITY","receipt_checks":[x,y],
            "same_runtime_typed_families":2,"primary_DGP_runs":0,"original_database_writes":0,
            "raw_historical_inputs_read":False,"raw_rows_exported":0,"real_orders":0,"esa_granted":False}
def main():
    os.umask(0o077)
    q=argparse.ArgumentParser();q.add_argument("action",choices=("prepare","controls","verify"))
    q.add_argument("--x06c-db",type=Path);q.add_argument("--x07b-db",type=Path);a=q.parse_args()
    try:
        if a.action=="prepare":out=prepare()
        else:
            m=imports()
            out=controls(*m) if a.action=="controls" else verify(a,*m)
        print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False));return 0
    except Exception as e:
        print(json.dumps({"status":"HOLD","reason_type":type(e).__name__,"raw_rows_exported":0,"real_orders":0},sort_keys=True));return 2
if __name__=="__main__":raise SystemExit(main())
