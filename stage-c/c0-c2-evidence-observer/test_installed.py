#!/usr/bin/env python3
"""Build/install one fixed read-only C2 evidence wheel offline, then invoke actual CLI."""
import argparse,base64,csv,hashlib,importlib.metadata as md,io,json,os,stat,subprocess,sys,time,zipfile
from pathlib import Path
PINS={"pyproject.toml":"0810ec35447450d7708b85f5b440761e5927d466ce524451e215b22bb680da1b","src/df_fr_c_observe_evidence/__init__.py":"14b77135bc073fdeb1237b9a9839a6a22ce02d1f71d7f9169b627836b195e7cb","src/df_fr_c_observe_evidence/sync_contract.py":"8d0c8eaa32456bfb569d39496450749aa2665885414f49ffda70fdcc0b53d764","src/df_fr_c_observe_evidence/c_profile.py":"7dfcdc6711ea695729e5864ee194ec07e9eaf2c2b87fd3e7dcfa7fd70e0d9546","src/df_fr_c_observe_evidence/source-pins.json":"51f84359cbfe50f8dfb2400038fd53094ef2c34dea1cf8c82ead326c77f81fe6","src/df_fr_c_observe_evidence/entry.py":"a0ac49aa5eb3d9e3b0d19bcc1a67b698c4610b6430251183f0fa8c31a462edb6"}
DB_PIN="af3c87efd0bfa825073868f2aa5346653253a374bfd20b52ddf90a3218ede0b2"
WHEEL_NAME="df_fr_c_observe_evidence-0.1.0-py3-none-any.whl"
TOOLS={"pip":"26.3","setuptools":"84.2.1","wheel":"0.48.0"}
def need(x,s):
    if not x:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")+b"\n"
def save(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"READBACK")
def snapshot(p):
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=4*1024*1024 and not any(Path(str(p)+z).exists() for z in ("-wal","-shm","-journal")),"CLOSED_DB")
    h=sha(p.read_bytes());need(h==DB_PIN,"SOURCE_DB_PIN");return h
def source_check(r):
    return {n:sha((r/n).read_bytes()) for n in PINS}
def verify_wheel(p):
    with zipfile.ZipFile(p) as z:
        members=z.namelist();need(len(members)==len(set(members)) and z.testzip() is None,"WHEEL_INTEGRITY")
        pkg="df_fr_c_observe_evidence/";di="df_fr_c_observe_evidence-0.1.0.dist-info/"
        expected={n.removeprefix("src/"):h for n,h in PINS.items() if n.startswith("src/")}
        need(set(n for n in members if n.startswith(pkg))==set(expected) and all(n.startswith(pkg) or n.startswith(di) for n in members),"WHEEL_PAYLOAD")
        need(all(sha(z.read(n))==h for n,h in expected.items()),"WHEEL_SOURCE_PINS")
        metadata=z.read(di+"METADATA").decode("utf-8");need("Name: df-fr-c-observe-evidence\n" in metadata and "Version: 0.1.0\n" in metadata and "Requires-Dist:" not in metadata,"WHEEL_METADATA")
        need(z.read(di+"entry_points.txt").decode("utf-8").strip()=="[console_scripts]\ndf-fr-c-observe-evidence = df_fr_c_observe_evidence.entry:main","WHEEL_ENTRYPOINT")
        record=list(csv.reader(io.StringIO(z.read(di+"RECORD").decode("utf-8"))));need(len(record)==len(members) and {r[0] for r in record}==set(members),"WHEEL_RECORD_COVERAGE")
        for n,h,l in record:
            if n==di+"RECORD":need(h==l=="","WHEEL_RECORD_SELF")
            else:
                b=z.read(n);need(h=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=") and l==str(len(b)),"WHEEL_RECORD_PIN")
        return {"bytes":p.stat().st_size,"sha256":sha(p.read_bytes()),"members":len(members),"source_files":expected,"zero_dependencies":True}
def run(src,db,root):
    os.umask(0o077);root.mkdir(mode=0o700,exist_ok=False)
    versions={k:md.version(k) for k in TOOLS}
    need(versions==TOOLS and (3,12)<=sys.version_info[:2]<(3,14),"OFFLINE_BUILD_TOOLS")
    original=source_check(src);need(original==PINS,"SOURCE_PIN")
    dbpin=snapshot(db);build=root/"build-src";build.mkdir(mode=0o700)
    for n,h in PINS.items():
        p=build/n;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);b=(src/n).read_bytes();need(sha(b)==h,"SOURCE_PIN");save(p,b)
    wheelhouse=root/"wheelhouse";wheelhouse.mkdir(mode=0o700)
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME","PIP_INDEX_URL","PIP_EXTRA_INDEX_URL")}
    env.update(PIP_NO_INDEX="1",PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_CONFIG_FILE=os.devnull,PYTHONDONTWRITEBYTECODE="1")
    calls=[];checks=[];t=time.monotonic()
    def check(k,v):need(v,k);checks.append(k)
    def call(label,argv,expect=0,as_json=False):
        try:r=subprocess.run(argv,cwd=root,env=env,capture_output=True,timeout=60)
        except subprocess.TimeoutExpired as e:
            save(root/(label+".stdout"),e.stdout or b"");save(root/(label+".stderr"),e.stderr or b"");raise ValueError("TIMEOUT_HOLD") from None
        save(root/(label+".stdout"),r.stdout);save(root/(label+".stderr"),r.stderr)
        row={"label":label,"exit":r.returncode,"stdout_bytes":len(r.stdout),"stdout_sha256":sha(r.stdout),"stderr_bytes":len(r.stderr),"stderr_sha256":sha(r.stderr)}
        save(root/(label+".receipt"),enc(row));calls.append(row)
        check(label+"_EXIT",r.returncode==expect)
        return json.loads(r.stdout) if as_json else r.stdout
    call("offline-wheel",[sys.executable,"-B","-m","pip","wheel","--no-index","--no-deps","--no-build-isolation","--wheel-dir",str(wheelhouse),str(build)])
    wheel=wheelhouse/WHEEL_NAME;need(wheel.is_file() and {p.name for p in wheelhouse.iterdir()}=={WHEEL_NAME},"FIXED_WHEEL")
    wp=verify_wheel(wheel);checks.append("WHEEL_SOURCE_AND_RECORD_PINS")
    venv=root/"venv";call("isolated-venv",[sys.executable,"-B","-m","venv",str(venv)])
    python=venv/"bin"/"python";cli=venv/"bin"/"df-fr-c-observe-evidence"
    call("offline-install",[str(python),"-B","-m","pip","install","--no-index","--no-deps",str(wheel)])
    check("CLI_EXISTS",cli.is_file() and not cli.is_symlink())
    i=call("installed-identity",[str(cli),"identity"],as_json=True)
    check("IDENTITY",i["distribution"]=="df-fr-c-observe-evidence" and i["version"]=="0.1.0" and i["runtime_dependencies"]==0 and i["read_only"] is True and i["real_execution_authorized"] is False and i["fixed_receiver_sha256"]==dbpin)
    args=["--database",str(db),"--database-sha256",dbpin]
    now=call("installed-current-status",[str(cli),"status",*args],as_json=True)
    check("ACTUAL_EXPIRED_EMPTY",now["status"]=="UNKNOWN" and now["reason"]=="EXPIRED" and now["rows"]==[] and now["source_currentness"]=="UNKNOWN" and now["controls"]=="READ_ONLY" and now["database_unchanged"] is True)
    arc=call("installed-history",[str(cli),"archive",*args],as_json=True)
    check("HISTORY_NOT_CURRENT",arc["status"]=="ARCHIVED_HISTORICAL_EVIDENCE_NOT_CURRENT" and arc["history_count"]==3 and arc["current_rows"]==[] and arc["source_currentness"]=="UNKNOWN" and arc["actual_C5_feedback"]=="NOT_RUN" and arc["real_execution_authorized"] is False)
    check("SEPARATE_HISTORICAL_STATES",[r["unknown"]["reserve_paper_ticks"] for r in arc["history"]]==[78,26,0] and all(r["pool"]["reserve_paper_ticks"]==78 and r["pool"]["state"]=="HOLD_EXTERNAL_UNKNOWN" and r["combined_account"] is False and r["new_risk_authorized"] is False for r in arc["history"]))
    reopened=call("installed-history-reopen",[str(cli),"archive",*args],as_json=True)
    check("REOPEN_IDENTICAL",reopened==arc and (root/"installed-history-reopen.stdout").read_bytes()==(root/"installed-history.stdout").read_bytes())
    q=call("wrong-pin",[str(cli),"status","--database",str(db),"--database-sha256","0"*64],expect=2,as_json=True)
    check("WRONG_PIN_EMPTY",q["status"]=="HOLD" and q["rows"]==[] and q["reason"]=="EXPECTED_SNAPSHOT_PIN")
    missing=root/"not-created.sqlite"
    q=call("missing-db",[str(cli),"archive","--database",str(missing),"--database-sha256",dbpin],expect=2,as_json=True)
    check("MISSING_DB_EMPTY",q["status"]=="HOLD" and q["rows"]==[] and not missing.exists())
    check("ORIGINAL_DB_AND_SOURCE_UNCHANGED",snapshot(db)==dbpin and source_check(src)==original and source_check(build)==original)
    result={"status":"PASS_SCOPED_C0_INSTALLED_READ_ONLY_EVIDENCE","version":"0.1.0","build_tools":versions,"python":sys.version.split()[0],"wheel":wp,"checks":checks,"check_count":len(checks),"calls":calls,
        "original_db_sha256":dbpin,"database_unchanged":True,"source_unchanged":True,"identity":i,"current_status":now,"history":arc,"new_lifecycle_runs":0,"new_receiver_runs":0,"real_orders":0,"real_funds":False,"real_execution_authorized":False,"actual_C5_feedback":"NOT_RUN","new_fees":False,"elapsed_s":time.monotonic()-t}
    save(root/"actual.json",enc(result));return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--database",type=Path,required=True);p.add_argument("--workdir",type=Path,required=True);a=p.parse_args()
    try:o=run(a.source.resolve(),a.database.absolute(),a.workdir.absolute());sys.stdout.buffer.write(enc(o));return 0
    except (ValueError,TypeError,KeyError,OSError,md.PackageNotFoundError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
        reason=str(e);reason=reason if reason.isascii() and reason.isupper() and len(reason)<=100 and all(z.isalnum() or z=="_" for z in reason) else "OFFLINE_INSTALL_HOLD"
        sys.stdout.buffer.write(enc({"status":"HOLD_NO_MORE_ACTION","reason":reason,"real_orders":0}));return 2
if __name__=="__main__":raise SystemExit(main())
