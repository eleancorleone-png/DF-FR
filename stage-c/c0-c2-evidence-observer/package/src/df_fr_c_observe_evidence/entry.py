"""Installed fixed closed artificial C2 evidence reader; no execution or write path."""
import argparse,hashlib,importlib.metadata as md,json,sqlite3,stat,sys,time
from pathlib import Path
from . import __version__,c_profile as c,sync_contract as sync
DIST="df-fr-c-observe-evidence"
DB_PIN="af3c87efd0bfa825073868f2aa5346653253a374bfd20b52ddf90a3218ede0b2"
RECEIVER_REF="dd856a0332d6c1a8aa6a755fe71b48bab2145f8d"
SOURCE_PINS={"__init__.py":"14b77135bc073fdeb1237b9a9839a6a22ce02d1f71d7f9169b627836b195e7cb","sync_contract.py":"8d0c8eaa32456bfb569d39496450749aa2665885414f49ffda70fdcc0b53d764","c_profile.py":"7dfcdc6711ea695729e5864ee194ec07e9eaf2c2b87fd3e7dcfa7fd70e0d9546","source-pins.json":"51f84359cbfe50f8dfb2400038fd53094ef2c34dea1cf8c82ead326c77f81fe6"}
def need(ok,reason):
    if not ok:raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")+b"\n"
def identity():
    root=Path(__file__).resolve().parent
    dist=md.distribution(DIST)
    scripts=[(e.name,e.value) for e in dist.entry_points if e.group=="console_scripts"]
    installed=Path(dist.locate_file("df_fr_c_observe_evidence")).resolve()
    need(dist.version==__version__=="0.1.0" and not dist.requires and sys.prefix!=sys.base_prefix and installed==root and installed.is_relative_to(Path(sys.prefix).resolve()),"PACKAGE_IDENTITY")
    need(scripts==[("df-fr-c-observe-evidence","df_fr_c_observe_evidence.entry:main")],"ENTRYPOINT_IDENTITY")
    need(set(x.name for x in root.iterdir() if x.is_file())==set(SOURCE_PINS)|{"entry.py"} and all(not (root/n).is_symlink() and sha((root/n).read_bytes())==h for n,h in SOURCE_PINS.items()),"PACKAGE_SOURCE_PIN")
    need(Path(c.__file__).resolve()==root/"c_profile.py" and Path(sync.__file__).resolve()==root/"sync_contract.py" and all(not hasattr(sync,n) for n in ("initialize","put","from_projection")),"READ_ONLY_SOURCE_IDENTITY")
    return {"distribution":DIST,"version":dist.version,"entrypoint":"df-fr-c-observe-evidence","runtime_dependencies":0,"source_pins":SOURCE_PINS,"receiver_ref":RECEIVER_REF,"fixed_receiver_sha256":DB_PIN,"read_only":True,"real_execution_authorized":False}
def snapshot(path,expected):
    # The caller must provide the known actual receiver pin before any file open.
    need(expected==DB_PIN,"EXPECTED_SNAPSHOT_PIN")
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=4*1024*1024 and not any(Path(str(path)+s).exists() for s in ("-wal","-shm","-journal")),"CLOSED_DB_REQUIRED")
    raw=path.read_bytes()
    need(len(raw)==st.st_size and sha(raw)==DB_PIN,"SNAPSHOT_PIN_MISMATCH")
    return DB_PIN
def observations(e,source_ms,received_ms):
    p=e["content"]["samples"]["pool"]["evidence"];u=e["content"]["samples"]["unknown"]["evidence"]
    x=p["summary"];y=u["summary"]
    return {"revision":e["revision"],"historical_selector":e["content"]["historical_selector"],"observer_read_ms":source_ms,"received_ms":received_ms,
        "source_fact_time":"UNKNOWN","source_currentness":"UNKNOWN","pool":{"source_db_sha256":p["source_db_sha256"],"evidence_sha256":e["content"]["samples"]["pool"]["evidence_sha256"],"state":x["status"],"reserve_paper_ticks":x["pool_reserve"],"current_version":x["current_version"],"unresolved_external":x["external_unknown"]},
        "unknown":{"source_db_sha256":u["source_db_sha256"],"evidence_sha256":e["content"]["samples"]["unknown"]["evidence_sha256"],"phase":y["phase"],"reserve_paper_ticks":y["reserve"],"remaining_coupon_ticks":y["remaining"],"holding_coupon_ticks":y["holding"],"historical_unknown_facts":y["historical_unknown_facts"],"unresolved":y["unknown"]},
        "combined_account":False,"new_risk_authorized":False,"real_execution_authorized":False,"real_orders":0}
def inspect(path,pin,mode):
    before=snapshot(path,pin)
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        need(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)] and db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()==[("display_binding",),("display_snapshots",)],"RECEIVER_INTEGRITY")
        need(db.execute("SELECT singleton,lineage,epoch,origin FROM display_binding").fetchall()==[(1,c.LINEAGE,c.EPOCH,c.ORIGIN)],"RECEIVER_LINEAGE")
        rows=db.execute("SELECT revision,envelope,envelope_sha,content_sha,source_ms,received_ms FROM display_snapshots ORDER BY revision").fetchall()
        need([x[0] for x in rows]==[1,2,3],"HISTORY_SCOPE")
        history=[];prev=None
        for rev,body,h,ch,source,received in rows:
            e=json.loads(body);c.check_envelope(e)
            need(enc(e)[:-1].decode("ascii")==body and sync.digest(e)==h and e["content_sha256"]==ch==sync.digest(e["content"]) and e["revision"]==rev and sync.stamp(e["source_read_at"])==source and 0<=source<=received and received-source<=sync.TTL_MS,"HISTORY_PIN")
            need(prev is None or (source>prev[0] and received>=prev[1]),"HISTORY_CLOCK_ORDER")
            prev=(source,received)
            history.append(observations(e,source,received))
        if mode=="archive":
            out={"status":"ARCHIVED_HISTORICAL_EVIDENCE_NOT_CURRENT","history":history,"history_count":3,"current_rows":[]}
        else:
            # Actual local wall clock through the original receiver's view, never an invented replay clock.
            v=sync.view(db,time.time_ns()//1000000)
            if v["status"]=="RECENT_C_OBSERVATION_NOT_LIVE":
                need(v["snapshot"]["revision"]==3,"LATEST_VIEW_IDENTITY")
                out={"status":v["status"],"reason":None,"rows":[history[-1]],"displayed_ms":v["displayed_ms"]}
            else:
                need(v["status"]=="UNKNOWN" and v["snapshot"] is None,"FAIL_CLOSED_VIEW")
                out={"status":"UNKNOWN","reason":v["reason"],"rows":[],"displayed_ms":v["displayed_ms"]}
        db.rollback()
    finally:db.close()
    need(snapshot(path,pin)==before,"DATABASE_CHANGED")
    return {**out,"distribution":DIST,"version":__version__,"source_ref":RECEIVER_REF,"receiver_sha256":before,"scope":"FIXED_ARTIFICIAL_CLOSED_EVIDENCE_ONLY",
        "source_fact_time":"UNKNOWN","source_currentness":"UNKNOWN","owner_identity_verified":False,"live_service":False,"combined_account":False,
        "controls":"READ_ONLY","actual_C5_feedback":"NOT_RUN","real_execution_authorized":False,"real_orders":0,"real_funds":False,"database_unchanged":True}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);sub=p.add_subparsers(dest="action",required=True);sub.add_parser("identity",allow_abbrev=False)
    for n in ("status","archive"):
        a=sub.add_parser(n,allow_abbrev=False);a.add_argument("--database",type=Path,required=True);a.add_argument("--database-sha256",required=True)
    x=p.parse_args(argv)
    try:
        ident=identity()
        o=ident if x.action=="identity" else inspect(x.database,x.database_sha256,x.action)
        print(enc(o).decode("ascii"),end="");return 0
    except (OSError,ValueError,TypeError,KeyError,ImportError,md.PackageNotFoundError,sqlite3.Error) as e:
        reason=str(e);reason=reason if reason.isascii() and reason.isupper() and len(reason)<=100 and all(z.isalnum() or z=="_" for z in reason) else "READ_ONLY_EVIDENCE_UNAVAILABLE"
        print(enc({"status":"HOLD","reason":reason,"rows":[],"source_currentness":"UNKNOWN","real_execution_authorized":False,"real_orders":0}).decode("ascii"),end="");return 2
if __name__=="__main__":raise SystemExit(main())
