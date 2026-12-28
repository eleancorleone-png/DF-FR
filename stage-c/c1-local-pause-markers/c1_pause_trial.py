#!/usr/bin/env python3
"""Run one fixed C1 synthetic pause/stop-marker fixture. No external operations."""
import argparse,datetime as dt,hashlib,json,os,re,sqlite3,stat,subprocess,sys,time
from pathlib import Path
BUNDLE="848f42fc9636653146bf8930fa98ca58b9fab5f96319f5d65c0d09add69bb7c9"
PINS={"df_fr_c/__init__.py":"7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea","df_fr_c/ledger_mock.py":"6f648e8048795638432ce2067fc4e4c7af62db562290fb9f7df5f27fe7d965cf","df_fr_c/ledger_oracle.py":"dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1","df_fr_c/mock_contract.py":"a1dac1d027318edb140d28176529593107bb4ce1f56e761d796e07cccc73350a","df_fr_c/unknown_effect_oracle.py":"97768c224a9ff2a59c31fef999fb48a2176b3e2721acb406f1dcdc0324cd23eb","df_fr_c/pause_effect.py":"8d529e41529969270902310fa1a137c6ecf52d9fef9c19a72dd7662f79e96cae","df_fr_c/pause_oracle.py":"d0d16058a21331e7aa797a8bba436992bbedcda93a667448dcbe7b5306e24ccb"}
APP=0x44464350
SCOPE="STAGE_C_FIXED_ARTIFICIAL_PAUSE_EFFECT_ONLY"
def need(x,s):
    if not x:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True).encode("ascii")+b"\n"
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def write(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"READBACK")
def closed(p):
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=4*1024*1024 and not any(Path(str(p)+z).exists() for z in ("-wal","-shm","-journal")),"CLOSED_DB")
    return sha(p.read_bytes())
def copy_closed(src,dst):
    h=closed(src);b=src.read_bytes();need(sha(b)==h,"COPY_SOURCE_CHANGED");write(dst,b);need(closed(dst)==h==closed(src),"COPY_PIN");return h
def verify_core(root):
    d=root/"source";actual={str(x.relative_to(d)):sha(x.read_bytes()) for x in (d/"df_fr_c").iterdir() if x.is_file() and not x.is_symlink()}
    need(PINS==actual and len(list((d/"df_fr_c").iterdir()))==len(PINS),"SOURCE_PINS")
def materialize(root):
    raw=(Path(__file__).resolve().parent/"fixture-source-bundle.json").read_bytes();need(sha(raw)==BUNDLE,"BUNDLE_PIN")
    b=json.loads(raw);need(set(b["files"])==set(PINS),"BUNDLE_FILES")
    d=root/"source"/"df_fr_c";d.mkdir(mode=0o700,parents=True)
    for n,x in b["files"].items():
        data=x["content"].encode("utf-8");need(sha(data)==x["sha256"]==PINS[n] and len(data)==x["bytes"],"BUNDLE_FILE_PIN")
        write(root/"source"/n,data)
    verify_core(root)
def run(root):
    os.umask(0o077);root.mkdir(mode=0o700,exist_ok=False)
    need(not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700,"PRIVATE_ROOT")
    materialize(root);db=root/"pause-effect.sqlite";calls=[];checks=[];t=time.monotonic()
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")};env["PYTHONDONTWRITEBYTECODE"]="1"
    def check(k,x):need(x,k);checks.append(k)
    def cmd(name,*args,exit=0):
        start=utc()
        try:r=subprocess.run([sys.executable,"-B","-m","df_fr_c.pause_effect",*map(str,args)],cwd=root/"source",env=env,capture_output=True,timeout=30)
        except subprocess.TimeoutExpired as e:
            write(root/(name+".stdout"),e.stdout or b"");write(root/(name+".stderr"),e.stderr or b"");write(root/(name+".receipt"),enc({"status":"TIMEOUT_HOLD","started_utc":start,"finished_utc":utc()}));raise ValueError("TIMEOUT_HOLD") from None
        write(root/(name+".stdout"),r.stdout);write(root/(name+".stderr"),r.stderr)
        try:v=json.loads(r.stdout)
        except (ValueError,UnicodeError):v=None
        rec={"label":name,"exit":r.returncode,"stdout_bytes":len(r.stdout),"stdout_sha256":sha(r.stdout),"stderr_bytes":len(r.stderr),"stderr_sha256":sha(r.stderr),"started_utc":start,"finished_utc":utc(),"result":v}
        write(root/(name+".receipt"),enc(rec));calls.append(rec)
        check(name+"_EXIT",r.returncode==exit and not r.stderr and isinstance(v,dict));return v
    def step(label,name=None,exit=0):return cmd(name or label,"step",db,label,exit=exit)
    def read(name,p,expected):
        pin=closed(p);v=cmd(name,"reconcile",p)
        keys=("source_facts","ledger_events","posting_rows","cash_paper_ticks","holding_coupon_ticks","remaining_coupon_ticks","reserve_paper_ticks","fee_paper_ticks","phase","local_pause_requested","local_stop_requested","unresolved_cancel_or_remainder","artificial_cancel_confirmed")
        check(name+"_LITERAL",tuple(v[k] for k in keys)==expected and v["nominal_available_paper_ticks"]==v["cash_paper_ticks"]-v["reserve_paper_ticks"] and v["scope"]==SCOPE and v["real_orders"]==0 and v["real_funds"] is False and v["external_dispatches"]==0 and v["real_execution_authorized"] is False and v["new_risk_authorized"] is False and v["owner_identity_verified"] is False and v["actual_account_risk"]==v["actual_source_fact_time"]==v["external_stop_confirmation"]=="UNKNOWN" and v["balanced_by_unit"]=={"PAPER":0,"COUPON":0,"STAMP":0} and closed(p)==pin)
        return v
    cmd("init","init",db);step("opening");step("preexisting-reservation")
    x=read("known-before-pause",db,(2,1,4,1000,0,3,78,0,"KNOWN_RESERVATION",False,False,False,False))
    step("pause-request");p0=closed(db);p=root/"pause-state.sqlite";copy_closed(db,p)
    y=read("after-pause-reopened",db,(3,1,4,1000,0,3,78,0,"KNOWN_RESERVATION",True,False,False,False))
    check("PAUSE_HOLD_NOT_EXTERNAL_STOP",y["status"]=="HOLD_LOCAL_PAUSED_NEW_RISK" and y["responsibility_version"]==x["responsibility_version"]=="FIXED_ARTIFICIAL_V1" and y["reserve_paper_ticks"]==x["reserve_paper_ticks"] and closed(db)==p0)
    q=step("pause-request","replay-pause");check("PAUSE_REPLAY_NO_EFFECT",q["status"]=="REPLAY_NO_NEW_EFFECT" and closed(db)==p0)
    q=step("conflict-pause",exit=2);check("PAUSE_ID_CONFLICT_NO_CHANGE",q["status"]=="REFUSED" and closed(db)==p0)
    step("stop-request")
    z=read("after-stop-marker",db,(4,1,4,1000,0,3,78,0,"KNOWN_RESERVATION",True,True,False,False));check("STOP_MARKER_NO_EXTERNAL_EFFECT",z["status"]=="HOLD_LOCAL_PAUSED_NEW_RISK" and z["external_stop_confirmation"]=="UNKNOWN")
    q=step("risk-known-paused");check("KNOWN_STATE_NUMERIC_VS_LOCAL_GATE",q["status"]=="REFUSED_STOPPED" and q["numeric_without_pause"]=="ACCEPTED_MOCK" and q["actual_local_gate"]=="REFUSED_STOPPED" and q["hypothetical_only"] is True)
    step("cancel-ack-absent")
    a=read("ack-missing-still-reserved",db,(6,1,4,1000,0,3,78,0,"CANCEL_ACK_UNKNOWN",True,True,True,False))
    check("ACK_MISSING_NO_CLEAR",a["historical_ack_absent"]==1)
    h=closed(db);step("confirmed-cancel","premature-cancel-refused",exit=2);check("PREMATURE_CONFIRM_NO_EFFECT",closed(db)==h)
    step("late-partial")
    b=read("late-fact-while-paused",db,(7,2,9,949,2,1,26,1,"PARTIAL_UNKNOWN_REMAINDER",True,True,True,False));check("LATE_CONFIRMED_EFFECT_ONCE",b["responsibility_version"]=="FIXED_ARTIFICIAL_V1")
    h=closed(db);q=step("late-partial","replay-late-partial");check("LATE_REPLAY_NO_EFFECT",q["status"]=="REPLAY_NO_NEW_EFFECT" and closed(db)==h)
    step("confirmed-cancel")
    v=read("confirm-remainder-only",db,(8,2,9,949,2,0,0,1,"CONFIRMED_CANCELLED_REMAINDER",True,True,False,True));check("CANCEL_NOT_ZERO_HOLDINGS_OR_STOP",v["local_pause_requested"] is True and v["holding_coupon_ticks"]==2 and v["external_stop_confirmation"]=="UNKNOWN")
    q=step("risk-final-paused");check("FINAL_NUMERIC_VS_LOCAL_GATE",q["status"]=="REFUSED_STOPPED" and q["numeric_without_pause"]=="ACCEPTED_MOCK" and q["actual_local_gate"]=="REFUSED_STOPPED")
    y=read("final-reopened",db,(9,2,9,949,2,0,0,1,"CONFIRMED_CANCELLED_REMAINDER",True,True,False,True))
    final=closed(db)
    # Independently read literal source links and exact postings; no arithmetic mutation or extra lifecycle.
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as s:
        s.execute("PRAGMA query_only=ON")
        links=[list(z) for z in s.execute("SELECT source_id,linked_event FROM source_facts ORDER BY seq")]
        posts=[list(z) for z in s.execute("SELECT event_id,ordinal,mock_account,unit,delta FROM postings ORDER BY event_id,ordinal")]
        balances=[list(z) for z in s.execute("SELECT mock_account,unit,amount FROM balances WHERE amount!=0 ORDER BY mock_account,unit")]
        joined=[(json.loads(body)["target_event"],json.loads(body)["target_sha256"],eid,h) for body,eid,h in s.execute("SELECT f.payload,e.event_id,e.payload_sha256 FROM source_facts f JOIN events e ON e.event_id=f.linked_event ORDER BY f.seq")]
        facts=[{"id":sid,"payload_sha256":h,"payload":json.loads(body),"receipt":json.loads(rec)} for sid,h,body,rec in s.execute("SELECT source_id,payload_sha256,payload,receipt FROM source_facts ORDER BY seq")]
        app=s.execute("PRAGMA application_id").fetchone()[0];integrity=s.execute("PRAGMA integrity_check").fetchone()[0];fk=s.execute("PRAGMA foreign_key_check").fetchall()
        tables=[z[0] for z in s.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    check("LITERAL_LINKS",links==[["P01","L01"],["P02",None],["P03",None],["P04",None],["P05",None],["P06",None],["P07","L02"],["P08",None],["P09",None]])
    check("LITERAL_POSTINGS",posts==[["L01",0,"origin","PAPER",-1000],["L01",1,"wallet","PAPER",1000],["L01",2,"origin","COUPON",-6],["L01",3,"storage","COUPON",6],["L02",0,"storage","COUPON",-2],["L02",1,"wallet","COUPON",2],["L02",2,"wallet","PAPER",-51],["L02",3,"storage","PAPER",50],["L02",4,"fee-sink","PAPER",1]])
    check("LITERAL_BALANCES",balances==[["fee-sink","PAPER",1],["origin","COUPON",-6],["origin","PAPER",-1000],["storage","COUPON",4],["storage","PAPER",50],["wallet","COUPON",2],["wallet","PAPER",949]])
    check("LINKED_HASHES",len(joined)==2 and all(a==c and b==d for a,b,c,d in joined))
    check("SAME_ONE_LEDGER_SCHEMA",tables==["balances","events","postings","source_facts"] and integrity=="ok" and not fk and app==APP and final==closed(db))
    check("PAUSE_SNAPSHOT_PRESERVED",closed(p)==p0)
    verify_core(root)
    result={"status":"PASS_SCOPED_C1_ARTIFICIAL_LOCAL_PAUSE_MARKERS","new_fixture_runs":1,"checks":checks,"check_count":len(checks),"calls":calls,
        "final_db_sha256":final,"pause_snapshot_sha256":p0,"final_readonly":y,"source_facts":facts,"links":links,"postings":posts,"balances":balances,
        "source_pins":PINS,"existing_kernel_reused":True,"new_tables":0,"owner_identity_verified":False,"actual_external_control":"NOT_RUN",
        "actual_account_risk":"UNKNOWN","real_execution_authorized":False,"real_orders":0,"real_funds":False,"external_dispatches":0,"new_fees":False,
        "elapsed_s":time.monotonic()-t}
    write(root/"actual.json",enc(result));return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);a=p.parse_args()
    try:result=run(a.root.absolute());sys.stdout.buffer.write(enc(result));return 0
    except (ValueError,OSError,TypeError,KeyError,sqlite3.Error,subprocess.SubprocessError) as e:
        reason=str(e);reason=reason if re.fullmatch("[A-Z0-9_]{1,100}",reason) else "LOCAL_FIXTURE_HOLD"
        sys.stdout.buffer.write(enc({"status":"HOLD_NO_MORE_ACTION","reason":reason,"real_orders":0}));return 2
if __name__=="__main__":raise SystemExit(main())
