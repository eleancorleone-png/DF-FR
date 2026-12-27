"""X07b isolated-copy patch and private execution entry. Never prints per-anchor distances.
Place beside fixed reference_donor.py and exact x07a.py; copy an existing
0.5.9 runtime to ./portable-runtime before running prepare.
"""
from pathlib import Path
import argparse, hashlib, importlib, json, os, stat, sys

ROOT=Path(__file__).resolve().parent
PKG=ROOT/"portable-runtime"/"src"/"df_fr_runtime"
PINS={"contract.py":"0392614284737101e24a002a58937e1f3e3de509628601d80aa241dc61322be4",
      "research_experiment.py":"c93db6a9addbf95ac87af7a00e68028b4a00781424972ba7f60613541e0324d9",
      "worker.py":"4c62babc21822f737d649bcd5473c199d73bf16e54afff10fee807771dbc04b5",
      "task_store.py":"665398bf8f4ea2022853a0c929c535cd15b7551f3ff68e9d2c0417fe5b85c364",
      "engine.py":"5c4d872d6783249b137a35924367c394bd72509bec23e98e498e95af58665740"}
BASE_PAIRS={(PINS["contract.py"],PINS["task_store.py"]):"fixed_research_branch",
            ("85c3d3d6a2696156eb79cce3c738a22f210dfaef853a589c85f16bc919b68473","b3551976f8d7c6d551fc1f4a15d7ad3ec09e649200f824e64cfcadcb17cc77c2"):"fixed_feedback_child_0.5.9"}
DONOR_SHA="e701d55de4d156b988e508c57ae6cbd3be17867ea03fa1048c0f81c6766445b4"
READER_SHA="e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc"
SCHEMA="df-fr/fixed-reference-donor-selection-spec/v0.1"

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
    b="    if type(obj) is dict and obj.get('schema')=='"+SCHEMA+"':\n        from .reference_donor import parse_obj\n        return parse_obj(obj)\n"+a
    return splice(s,a,b)

def patch_research(s):
    a="def run(spec):\n    from .research_catalog"
    b="def run(spec):\n    from .reference_donor import DonorSpec,run as run_donor\n    if isinstance(spec,DonorSpec):return run_donor(spec)\n    from .research_catalog"
    s=splice(s,a,b)
    a="def verified_receipt(spec,receipt):\n"
    b=a+"    from .reference_donor import DonorSpec,verified_receipt as verify_donor\n    if isinstance(spec,DonorSpec):return verify_donor(spec,receipt)\n"
    return splice(s,a,b)

def new_bytes(raws):
    return {"contract.py":patch_contract(raws["contract.py"].decode()).encode(),
            "research_experiment.py":patch_research(raws["research_experiment.py"].decode()).encode()}

def exclusive(p,b):
    with p.open("xb") as f:f.write(b)

def prepare():
    need(PKG.is_dir() and PKG.resolve()==PKG,"ISOLATED_COPY_REQUIRED")
    need(not (PKG/"reference_donor.py").exists(),"PATCH_ALREADY_PRESENT")
    raw={n:pinned(PKG/n,h) for n,h in PINS.items() if n not in ("contract.py","task_store.py")}
    for n in ("contract.py","task_store.py"):
        f=PKG/n;need(f.is_file() and not f.is_symlink(),"BASE_FILE_MISSING");raw[n]=f.read_bytes()
    base_pair=(sh(raw["contract.py"]),sh(raw["task_store.py"]))
    need(base_pair in BASE_PAIRS,"BASE_PAIR_PIN")
    module=pinned(ROOT/"reference_donor.py",DONOR_SHA)
    patched=new_bytes(raw)
    for n,b in {**patched,"reference_donor.py":module}.items():compile(b,n,"exec")
    # The directory name/path is fixed to a new isolated runtime copy.
    # All pins and all compilation pass before replacing the two copy-only files.
    for n,b in patched.items():
        temp=PKG/(n+".x07b-new")
        exclusive(temp,b);os.replace(temp,PKG/n)
    exclusive(PKG/"reference_donor.py",module)
    print(json.dumps({"status":"PATCHED_ISOLATED_RUNTIME","checked_original_files":{n:sh(b) for n,b in raw.items()},"base_variant":BASE_PAIRS[base_pair],
                      "patched_files":{n:sh(b) for n,b in patched.items()},"donor_sha256":DONOR_SHA,
                      "raw_read":False,"real_orders":0},sort_keys=True))
    # Return patched pins for subsequent verify; caller preserves this receipt.

def imports():
    need(PKG.is_dir() and PKG.resolve()==PKG,"ISOLATED_COPY_REQUIRED")
    for n in ("worker.py","engine.py"):pinned(PKG/n,PINS[n])
    pinned(PKG/"reference_donor.py",DONOR_SHA)
    # Prove the current two files are precisely the expected narrow patches by
    # reversing exact inserted text and checking the upstream SHA.
    c=(PKG/"contract.py").read_text()
    ins="    if type(obj) is dict and obj.get('schema')=='"+SCHEMA+"':\n        from .reference_donor import parse_obj\n        return parse_obj(obj)\n"
    unpatched_c=sh(splice(c,ins,"").encode())
    ts=PKG/"task_store.py";need(ts.is_file() and not ts.is_symlink(),"BASE_STORE_MISSING")
    need((unpatched_c,sh(ts.read_bytes())) in BASE_PAIRS,"PATCHED_CONTRACT_STORE_PAIR_PIN")
    e=(PKG/"research_experiment.py").read_text()
    i1="    from .reference_donor import DonorSpec,run as run_donor\n    if isinstance(spec,DonorSpec):return run_donor(spec)\n"
    i2="    from .reference_donor import DonorSpec,verified_receipt as verify_donor\n    if isinstance(spec,DonorSpec):return verify_donor(spec,receipt)\n"
    need(sh(splice(splice(e,i1,""),i2,"").encode())==PINS["research_experiment.py"],"PATCHED_RESEARCH_PIN")
    sys.path.insert(0,str(PKG.parent))
    from df_fr_runtime import reference_donor, task_store, worker, contract
    for m in (reference_donor,task_store,worker,contract):
        need(Path(m.__file__).resolve().parent==PKG,"RUNTIME_IMPORT_ORIGIN")
    return reference_donor,task_store,worker,contract

def synthetic_panel(m):
    return [{"year":y,"asset":a,"distances":[[0.1+i*0.1,0.4-i*0.1,0.4-i*0.1,0.1+i*0.1] for i in range(4)]} for y,a in m.KEYS]

def controls(m,t,w,c):
    # Synthetic tiny finite panel, never read actual input.
    panel=synthetic_panel(m)
    payload=m.capture(panel);spec=c.parse(payload);raw=m.calculate(panel)
    need(m.independent_check(panel,raw),"CONTROL_ORACLE")
    # Ties within tolerance, including non-transitive approximate ties.
    near=[0.0,0.75e-12,1.5e-12,3.0e-12]
    need(m.ranks2(near)==m.ranks2_oracle(near) and sum(m.ranks2(near))==20,"CONTROL_TIES")
    for row in panel:
        vis=[d[:2] for d in row["distances"]]
        a=m.pick_visible(vis,row["year"],row["asset"],m.ranks2)
        altered=[d[:2]+[99.0,1.5] for d in row["distances"]]
        b=m.pick_visible([d[:2] for d in altered],row["year"],row["asset"],m.ranks2)
        need(a==b,"CONTROL_REVIEW_ISOLATION")
    receipt=m.wrap(spec,raw);need(m.verified_receipt(spec,receipt),"CONTROL_RECEIPT")
    bad=json.loads(c.canonical(receipt));bad["result"]["anchors"]=15
    bad["result_sha256"]=c.digest(bad["result"])
    need(not m.verified_receipt(spec,bad),"CONTROL_TAMPER")
    bad=json.loads(payload);bad["panel_sha256"]="0"*64
    try:c.parse(c.canonical(bad))
    except ValueError:pass
    else:raise Hold("CONTROL_BAD_PANEL_NOT_REFUSED")
    # Admission requires captured route; ordinary generic submit must refuse,
    # on an isolated synthetic control DB only.
    control=ROOT/"synthetic-controls.sqlite"
    need(not control.exists(),"CONTROL_DB_EXISTS")
    t.init(control);w.init(control)
    try:t.submit(control,payload)
    except t.TaskError:pass
    else:raise Hold("CONTROL_RAW_ADMISSION_NOT_REFUSED")
    admitted=t.submit(control,payload,_captured_experiment=True)
    key=admitted["task_key"]
    claim=w.claim(control,key,"x07b-synthetic-control")
    got=w.run_claimed(control,key,"x07b-synthetic-control",claim["generation"])
    need(got["status"]=="COMMITTED" and got["receipt"]==receipt,"CONTROL_WORKER")
    again=w.run_claimed(control,key,"x07b-synthetic-control",claim["generation"])
    need(again["status"]=="REPLAY" and again["receipt"]==receipt,"CONTROL_REPLAY")
    return {"status":"SYNTHETIC_CONTROLS_PASS","checks":["shape","ties","review_isolation","receipt_tamper","panel_pin",
            "generic_admission_refused","worker_commit","worker_replay"],"raw_read":False,"real_orders":0}

def preprocessor(m,input_dir):
    pinned(ROOT/"x07a.py",READER_SHA)
    # Fixed same-directory source module, not caller-supplied executable module.
    sys.path.insert(0,str(ROOT))
    reader=importlib.import_module("x07a")
    need(Path(reader.__file__).resolve()==ROOT/"x07a.py","READER_ORIGIN")
    # Require the exact expected file names and private mode, and check both
    # raw source hashes before interpretation via the existing pinned reader.
    bp=input_dir/"btc.csv"; ep=input_dir/"eth.csv"
    for p in (bp,ep):need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_SOURCE_FILE_MODE")
    need(stat.S_IMODE(input_dir.stat().st_mode)==0o700,"PRIVATE_SOURCE_DIRECTORY_MODE")
    rb=reader.read_bytes(bp,"BTC");re=reader.read_bytes(ep,"ETH")
    pb,cb=reader.read_panel(rb);pe,ce=reader.read_panel(re)
    need(cb==ce==3287,"SOURCE_COVERAGE")
    panels={"BTC":pb,"ETH":pe};result=[]
    for y,a in m.KEYS:
        anchor=panels[a][y,2];review=panels[a][y,3]
        xa=reader.acf(anchor);xr=reader.acf(review);need(xa is not None and xr is not None,"INVALID_ANCHOR_ACF")
        row=[]
        for donor in ("BTC","ETH"):
            for q in (0,1):
                d=panels[donor][y,q];xd=reader.acf(d);need(xd is not None,"INVALID_DONOR_ACF")
                row.append([reader.w1(anchor,d),abs(xa-xd),reader.w1(review,d),abs(xr-xd)])
        result.append({"year":y,"asset":a,"distances":row})
    pinned(ROOT/"x07a.py",READER_SHA)
    return m.panel_valid(result)

def execute(m,t,w,c,input_dir):
    # Only one actual run in new private DB. No panel stdout or public storage.
    db=ROOT/"x07b-private.sqlite"
    need(not db.exists(),"ACTUAL_DB_EXISTS_NO_REPLAY_FROM_ENTRY")
    control=ROOT/"synthetic-controls.sqlite"
    need(control.is_file(),"CONTROL_RUN_REQUIRED")
    expected_control=c.parse(m.capture(synthetic_panel(m)))
    with t._open(control,"ro") as con:
        cs,state,cr=t._load(con,t.task_key(expected_control))
    need(cs==expected_control and state=="COMPLETED" and m.verified_receipt(cs,cr),"CONTROL_RECEIPT_NOT_VALID")
    panel=preprocessor(m,input_dir)
    payload=m.capture(panel);spec=c.parse(payload)
    t.init(db);w.init(db)
    admitted=t.submit(db,payload,_captured_experiment=True)
    need(admitted["state"]=="PENDING","UNEXPECTED_ADMISSION")
    key=admitted["task_key"];claim=w.claim(db,key,"x07b-private-worker")
    got=w.run_claimed(db,key,"x07b-private-worker",claim["generation"])
    need(got["status"]=="COMMITTED","ACTUAL_NOT_COMMITTED")
    receipt=got["receipt"]
    replay=w.run_claimed(db,key,"x07b-private-worker",claim["generation"])
    need(replay["status"]=="REPLAY" and replay["receipt"]==receipt,"ACTUAL_REPLAY_MISMATCH")
    need(m.verified_receipt(spec,receipt),"ACTUAL_RECEIPT_CHECK")
    dump({"status":"ACTUAL_X07B_WORKER_COMMITTED","receipt":receipt,"task_key":key,
          "generation":claim["generation"],"replay":"PASS_NO_RECOMPUTE","raw_rows_exported":0,
          "actual_historical_execution_count":1,"private_panel_sha256":spec.panel_sha256,
          "receipt_sha256":c.digest(receipt),"real_orders":0})

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("prepare","control","execute"))
    p.add_argument("--private-input",type=Path)
    a=p.parse_args()
    try:
        if a.action=="prepare":prepare()
        else:
            m,t,w,c=imports()
            if a.action=="control":dump(controls(m,t,w,c))
            else:
                need(a.private_input is not None,"PRIVATE_INPUT_REQUIRED")
                execute(m,t,w,c,a.private_input.resolve())
    except Exception:
        # Do not echo an exception with possible file path or source text.
        dump({"status":"HOLD","reason":"PIN_CONTRACT_OR_EXECUTION_FAILURE","real_orders":0,"raw_rows_exported":0})
        return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
