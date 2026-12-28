#!/usr/bin/env python3
"""Local C2 read-only C5 archive observation demonstration; no service or control."""
import argparse,copy,datetime as dt,hashlib,json,os,re,shutil,sqlite3,stat,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
SYNC_PIN="c338f6eef856a68068d06252f3e1edc207879a6877c99904f430a118b3dca8be"
PROFILE_PIN="000ea19630e96f684780b96908af14b5d422d38978768d141057c3d1612d3603"
NODE_PIN="992d8a93fc88197e10f902556f4ba4a769df88f8aee065d4f332e3178ad96fff"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,s):
    if not x:raise ValueError(s)
need(sha((HERE/"sync_contract.py").read_bytes())==SYNC_PIN and sha((HERE/"c_profile.py").read_bytes())==PROFILE_PIN and sha((HERE/"c5-readview.mjs").read_bytes())==NODE_PIN,"FIXED_SOURCE_PIN")
# Exact original double-table receiver source imported from this isolated directory.
import c_profile as c
import sync_contract as sync
FILES={"pool-final":"pool.sqlite","unknown-waiting":"unknown-waiting.sqlite","unknown-postcommit":"unknown-postcommit.sqlite","unknown-final":"unknown.sqlite"}
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def now():return time.time_ns()//1000000
def write(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"LOCAL_READBACK")
def enc(v):return c.enc(v)
def closed(p):
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=4*1024*1024 and not any(Path(str(p)+x).exists() for x in ("-wal","-shm","-journal")),"CLOSED_DB")
    return sha(p.read_bytes())
def rootcheck(p):need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,"PRIVATE_ROOT")
def verify_c5(p):
    rootcheck(p)
    v={label:closed(p/name) for label,name in FILES.items()}
    need(v=={k:q["db_sha256"] for k,q in c.PINS["snapshot_pins"].items()},"C5_DB_PINS")
    return v
def record(root,filename):
    rootcheck(root)
    need(filename in ("envelope-1.json","envelope-2.json","envelope-3.json","wrong-source.json","conflict.json"),"ENVELOPE_NAME")
    b=(root/filename).read_bytes();e=json.loads(b)
    need(enc(e)==b,"NONCANONICAL")
    c.check_envelope(e)
    dbpath=root/"display.sqlite"
    if not dbpath.exists():
        need(e["revision"]==1 and filename=="envelope-1.json","INIT_SCOPE")
        fd=os.open(dbpath,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        db=sqlite3.connect(dbpath)
        try:sync.initialize(db,c.LINEAGE,c.EPOCH,c.ORIGIN)
        finally:db.close()
    with sqlite3.connect(dbpath.resolve().as_uri()+"?mode=rw",uri=True) as db:
        v=sync.put(db,e,now())
    return {"status":v,"revision":e["revision"],"real_orders":0,"controls":"READ_ONLY"}
def view(root,disconnect=False):
    rootcheck(root)
    if disconnect:return {"status":"UNKNOWN","reason":"DISCONNECTED","snapshot":None,"displayed_ms":now()}
    try:
        dbp=root/"display.sqlite"
        with sqlite3.connect(dbp.resolve().as_uri()+"?mode=ro",uri=True) as db:
            db.execute("PRAGMA query_only=ON")
            if db.execute("SELECT lineage,epoch,origin FROM display_binding").fetchone()!=(c.LINEAGE,c.EPOCH,c.ORIGIN):return {"status":"UNKNOWN","reason":"LINEAGE_UNKNOWN","snapshot":None,"displayed_ms":now()}
            return sync.view(db,now())
    except (OSError,sqlite3.Error):
        return {"status":"UNKNOWN","reason":"BACKEND_UNAVAILABLE","snapshot":None,"displayed_ms":now()}
def execute(root,c5root,projector):
    os.umask(0o077);root.mkdir(mode=0o700,exist_ok=False);rootcheck(root)
    need(c5root.resolve()!=root.resolve() and root.resolve() not in c5root.resolve().parents and c5root.resolve() not in root.resolve().parents,"DISTINCT_ROOTS")
    need(projector.is_file() and sha(projector.read_bytes())==c.PINS["projector_sha256"],"PROJECTOR_PIN")
    node=shutil.which("node");need(bool(node),"NODE_UNAVAILABLE")
    pins=verify_c5(c5root)
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")};env["PYTHONDONTWRITEBYTECODE"]="1"
    receipts=[];checks=[];t=time.monotonic()
    def check(label,ok):need(ok,label);checks.append(label)
    def call(label,argv,expected=0,data=None):
        st=utc()
        try:r=subprocess.run(argv,cwd=HERE,env=env,input=data,capture_output=True,timeout=30)
        except subprocess.TimeoutExpired as e:
            write(root/(label+".stdout"),e.stdout or b"");write(root/(label+".stderr"),e.stderr or b"");write(root/(label+".receipt"),enc({"status":"TIMEOUT_HOLD","started_utc":st,"finished_utc":utc()}));raise ValueError("CALL_TIMEOUT_HOLD") from None
        write(root/(label+".stdout"),r.stdout);write(root/(label+".stderr"),r.stderr)
        rec={"label":label,"started_utc":st,"finished_utc":utc(),"exit":r.returncode,"stdout_bytes":len(r.stdout),"stdout_sha256":sha(r.stdout),"stderr_bytes":len(r.stderr),"stderr_sha256":sha(r.stderr)}
        write(root/(label+".receipt"),enc(rec));receipts.append(rec)
        check(label+"_EXIT",r.returncode==expected and not r.stderr)
        return r.stdout
    def child(label,action,*argv,expected=0):
        return json.loads(call(label,[sys.executable,"-B",str(Path(__file__).resolve()),action,"--workdir",str(root),*map(str,argv)],expected))
    def render(label,v):
        return json.loads(call(label,[node,str(HERE/"c5-readview.mjs")],data=enc(v)))
    def observed(label,rev):
        # Existing C5 project action: only read exact closed snapshot. Never invoke run/consume/step.
        return call("source-"+str(rev)+"-"+label,[sys.executable,"-I","-B",str(projector),"project","--root",str(c5root),"--snapshot",label,"--source-pin",pins[label]])
    d=root/"display.sqlite";rows=[];last=None
    for rev,sel in enumerate(c.ORDER,1):
        a=observed("pool-final",rev);b=observed(sel,rev)
        e=c.from_samples(a,b,rev);c.check_envelope(e);fn="envelope-"+str(rev)+".json";write(root/fn,enc(e))
        q=child("record-"+str(rev),"record","--filename",fn);check("RECORDED_"+str(rev),q["status"]=="RECORDED_READ_ONLY")
        dbpin=closed(d);v=child("reopen-read-"+str(rev),"view");w=render("render-"+str(rev),v)
        expected=(78,26,0)[rev-1];y={x["key"]:x for x in w["rows"]}
        check("READVIEW_"+str(rev),w["status"]=="RECENT_C_OBSERVATION_NOT_LIVE" and w["revision"]==rev and w["historical_selector"]==sel and w["source_fact_time"]==w["source_currentness"]=="UNKNOWN" and w["combined_account"] is False and w["execution_authorized"] is False and w["controls"]=="READ_ONLY" and y["c-unknown-reserve"]["value"]==expected and y["c-pool-unknown"]["status"]=="HOLD" and y["c-pool-reserve"]["value"]==78 and y["c-recovery"]["status"]=="HOLD" and w["source_pins"]=={"pool":pins["pool-final"],"unknown":pins[sel]} and closed(d)==dbpin)
        rows.append(w);last=v
        if rev==1:
            q=child("exact-replay","record","--filename",fn);check("REPLAY_NO_CHANGE",q["status"]=="ALREADY_RECORDED" and closed(d)==dbpin)
    dbpin=closed(d)
    # Negative fixture only: change the observer receipt timestamp by one millisecond,
    # with same actual immutable evidence and same revision. Never call this a new actual read.
    x=copy.deepcopy(last["snapshot"])
    for k in ("pool","unknown"):
        z=x["content"]["samples"][k];ts=dt.datetime.fromisoformat(z["observer_read_at"])
        z["observer_read_at"]=(ts+dt.timedelta(milliseconds=1)).isoformat()
    conflict=c.from_samples(enc(x["content"]["samples"]["pool"]),enc(x["content"]["samples"]["unknown"]),x["revision"])
    write(root/"conflict.json",enc(conflict));q=child("conflict-refuse","record","--filename","conflict.json")
    check("VERSION_CONFLICT_NO_CHANGE",q["status"]=="VERSION_CONFLICT_NO_CHANGE" and closed(d)==dbpin)
    bad=copy.deepcopy(last["snapshot"]);bad["source_pin"]="0"*64
    write(root/"wrong-source.json",enc(bad));q=child("wrong-source-refuse","record","--filename","wrong-source.json",expected=2);check("WRONG_SOURCE_NO_CHANGE",q["status"]=="HOLD_NO_CHANGE" and closed(d)==dbpin)
    vv=copy.deepcopy(last);vv["snapshot"]["source_pin"]="0"*64
    w=render("render-wrong-source",vv);check("WRONG_SOURCE_CLEARED",w["status"]=="UNKNOWN" and w["rows"]==[])
    v=child("disconnect-read","view","--disconnect");w=render("render-disconnect",v);check("DISCONNECTED_CLEARED",w["status"]=="UNKNOWN" and w["rows"]==[] and w["reason"]=="DISCONNECTED" and closed(d)==dbpin)
    # Actual wall-clock expiry from the recorded earliest observer read, not a fabricated future timestamp.
    wait=max(0,(last["source_read_ms"]+60010-now())/1000)
    need(wait<=61,"CLOCK_WAIT_BOUND")
    time.sleep(wait)
    v=child("expired-read","view");w=render("render-expired",v);check("EXPIRED_CLEARED",v["reason"]=="EXPIRED" and w["status"]=="UNKNOWN" and w["rows"]==[] and closed(d)==dbpin)
    with sqlite3.connect(d.resolve().as_uri()+"?mode=ro",uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        history=db.execute("SELECT revision,envelope_sha,source_ms,received_ms FROM display_snapshots ORDER BY revision").fetchall()
        tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        integrity=db.execute("PRAGMA integrity_check").fetchone()[0]
    check("EXACT_EXISTING_DOUBLE_TABLES",tables==["display_binding","display_snapshots"] and [x[0] for x in history]==[1,2,3] and integrity=="ok" and closed(d)==dbpin)
    check("C5_SOURCE_UNCHANGED",verify_c5(c5root)==pins and sha(projector.read_bytes())==c.PINS["projector_sha256"])
    result={"status":"PASS_SCOPED_C2_C5_LOCAL_HISTORICAL_READ_ONLY","checks":checks,"check_count":len(checks),"calls":receipts,"sample_count":6,"history_count":3,"history":history,"actual_readviews":rows,"actual_expiry_wait_s":wait,"closed_display_sha256":dbpin,"source_db_pins":pins,"source_db_unchanged":True,"source_fact_time":"UNKNOWN","source_currentness":"UNKNOWN","real_orders":0,"real_funds":False,"execution_authorized":False,"actual_C5_feedback":"NOT_RUN","live_service":False,"owner_identity_verified":False,"controls":"READ_ONLY","elapsed_s":time.monotonic()-t}
    write(root/"actual.json",enc(result));return result
def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("run","record","view"));p.add_argument("--workdir",type=Path,required=True);p.add_argument("--c5-root",type=Path);p.add_argument("--c5-projector",type=Path);p.add_argument("--filename");p.add_argument("--disconnect",action="store_true");a=p.parse_args()
    try:
        os.umask(0o077)
        if a.action=="run":
            need(a.c5_root and a.c5_projector and not (a.filename or a.disconnect),"OPTIONS");v=execute(a.workdir.absolute(),a.c5_root.absolute(),a.c5_projector.absolute())
        elif a.action=="record":
            need(a.filename and not (a.c5_root or a.c5_projector or a.disconnect),"OPTIONS");v=record(a.workdir.absolute(),a.filename)
        else:
            need(not (a.filename or a.c5_root or a.c5_projector),"OPTIONS");v=view(a.workdir.absolute(),a.disconnect)
        sys.stdout.buffer.write(enc(v));return 0
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,subprocess.SubprocessError) as exc:
        reason=str(exc);reason=reason if re.fullmatch("[A-Z0-9_]{1,100}",reason) else "LOCAL_CONTRACT_HOLD"
        sys.stdout.buffer.write(enc({"status":"HOLD_NO_CHANGE","reason":reason,"real_orders":0}));return 2
if __name__=="__main__":raise SystemExit(main())
