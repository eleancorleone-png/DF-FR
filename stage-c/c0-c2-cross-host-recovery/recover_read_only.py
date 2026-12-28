#!/usr/bin/env python3
"""Restore only the exact artificial C0 wheel and C2 closed receiver on original WSL."""
import argparse, hashlib, io, json, os, stat, subprocess, sys, time, zipfile
from pathlib import Path, PurePosixPath

C0=(63580,"3e02fc16ce425d6e5ea383c44bcfbe13f5710be8347d66e3c8b61ff777e78dac")
C2=(102527,"0541196f459f9327add79b7771c5a30cfbbe2bc22b2c891eb8309f2551dd9a89")
WHEEL="df_fr_c_observe_evidence-0.1.0-py3-none-any.whl"
WHEEL_PIN=(12365,"dcca5d210a1b980768dc3745cf457e0ba9176b6d2977a51a84283ec419690283")
DB_PIN="af3c87efd0bfa825073868f2aa5346653253a374bfd20b52ddf90a3218ede0b2"
REF="dd856a0332d6c1a8aa6a755fe71b48bab2145f8d"

def need(ok,reason):
    if not ok:raise ValueError(reason)
def digest(x):return hashlib.sha256(x).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")+b"\n"
def pinned(p,pin):
    st=p.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size==pin[0],"ARCHIVE_FILE_OR_SIZE")
    b=p.read_bytes()
    need((len(b),digest(b))==pin,"ARCHIVE_DIGEST")
    return b
def member(raw,name,count,max_bytes):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        names=[x.filename for x in infos]
        need(len(infos)==count and len(set(names))==count,"ARCHIVE_MEMBERS")
        m=[x for x in infos if PurePosixPath(x.filename).name==name]
        need(len(m)==1,"ARCHIVE_SELECTED_MEMBER")
        x=m[0];mode=x.external_attr>>16
        need(not x.is_dir() and not stat.S_ISLNK(mode) and 0<x.file_size<=max_bytes and not x.flag_bits&1,"ARCHIVE_SELECTED_TYPE")
        # No path from archive is ever used as a filesystem destination.
        b=z.read(x)
        need(len(b)==x.file_size,"ARCHIVE_SELECTED_LENGTH")
        return b
def save(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(stat.S_IMODE(p.stat().st_mode)==0o600 and p.read_bytes()==b,"PRIVATE_READBACK")
def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ("c0-zip","c2-zip","existing-pip-python","workdir"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    os.umask(0o077)
    root=a.workdir.absolute()
    receipts=[];checks=[];started=time.monotonic();created=False
    env={k:v for k,v in os.environ.items() if not k.startswith("PIP_") and k not in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP")}
    env.update(PIP_NO_INDEX="1",PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_CONFIG_FILE=os.devnull,PIP_NO_CACHE_DIR="1",PYTHONDONTWRITEBYTECODE="1")
    def check(reason,ok):need(ok,reason);checks.append(reason)
    def call(label,argv,as_json=False):
        try:r=subprocess.run(argv,cwd=root,env=env,capture_output=True,timeout=60)
        except subprocess.TimeoutExpired as e:
            save(root/(label+".stdout"),e.stdout or b"")
            save(root/(label+".stderr"),e.stderr or b"")
            raise ValueError("TIMEOUT_HOLD") from None
        save(root/(label+".stdout"),r.stdout);save(root/(label+".stderr"),r.stderr)
        q={"label":label,"exit":r.returncode,"stdout_bytes":len(r.stdout),"stderr_bytes":len(r.stderr),"stdout_sha256":digest(r.stdout),"stderr_sha256":digest(r.stderr)}
        receipts.append(q);save(root/(label+".receipt"),enc(q))
        check(label.upper().replace("-","_")+"_EXIT",r.returncode==0)
        return json.loads(r.stdout) if as_json else r.stdout
    try:
        check("ORIGINAL_ORDINARY_WSL",sys.platform=="linux" and os.getuid()==1000 and (3,12)==sys.version_info[:2] and "microsoft" in os.uname().release.lower())
        check("NEW_DIRECT_HOME_DIRECTORY",root.parent.resolve()==Path.home().resolve() and not root.exists() and not root.is_symlink())
        # Validate both immutable user-transferred archives and selected bytes before creating a directory.
        c0=pinned(a.c0_zip,C0);c2=pinned(a.c2_zip,C2)
        wb=member(c0,WHEEL,55,WHEEL_PIN[0]);dbb=member(c2,"display.sqlite",87,4*1024*1024)
        check("INPUT_WHEEL_PIN",(len(wb),digest(wb))==WHEEL_PIN)
        check("INPUT_DB_PIN",digest(dbb)==DB_PIN)
        root.mkdir(mode=0o700);created=True
        check("PRIVATE_DIRECTORY",stat.S_IMODE(root.stat().st_mode)==0o700)
        wheel=root/WHEEL;db=root/"display.sqlite";save(wheel,wb);save(db,dbb)
        pip_python=a.existing_pip_python.absolute()
        check("EXISTING_AUTHORIZED_PIP_PATH",pip_python.is_file() and pip_python.parent.name=="bin" and pip_python.parent.parent.name=="venv" and pip_python.is_relative_to(Path.home()) and not pip_python.is_relative_to(root))
        venv=root/"venv";py=venv/"bin"/"python";cli=venv/"bin"/"df-fr-c-observe-evidence"
        call("new-venv",[sys.executable,"-B","-m","venv","--without-pip",str(venv)])
        # pip --python explicitly targets the NEW venv; no dependencies, index, cache, or compile.
        call("offline-install",[str(pip_python),"-B","-m","pip","--python",str(py),"install","--no-index","--no-deps","--no-cache-dir","--no-compile",str(wheel)])
        check("NEW_CLI",cli.is_file() and not cli.is_symlink())
        ident=call("identity",[str(cli),"identity"],True)
        check("IDENTITY",ident["distribution"]=="df-fr-c-observe-evidence" and ident["version"]=="0.1.0" and ident["runtime_dependencies"]==0 and ident["read_only"] is True and ident["real_execution_authorized"] is False and ident["fixed_receiver_sha256"]==DB_PIN and ident["receiver_ref"]==REF)
        args=["--database",str(db),"--database-sha256",DB_PIN]
        now=call("status",[str(cli),"status",*args],True)
        check("EXPIRED_EMPTY",now["status"]=="UNKNOWN" and now["reason"]=="EXPIRED" and now["rows"]==[] and now["source_currentness"]=="UNKNOWN" and now["controls"]=="READ_ONLY" and now["database_unchanged"] is True)
        arc=call("archive",[str(cli),"archive",*args],True)
        check("HISTORICAL_ONLY",arc["status"]=="ARCHIVED_HISTORICAL_EVIDENCE_NOT_CURRENT" and arc["history_count"]==3 and arc["current_rows"]==[] and arc["source_currentness"]=="UNKNOWN" and arc["actual_C5_feedback"]=="NOT_RUN" and arc["real_execution_authorized"] is False and arc["real_orders"]==0 and arc["real_funds"] is False)
        check("HISTORICAL_RESERVES",[x["unknown"]["reserve_paper_ticks"] for x in arc["history"]]==[78,26,0] and all(x["pool"]["reserve_paper_ticks"]==78 and x["pool"]["state"]=="HOLD_EXTERNAL_UNKNOWN" and x["combined_account"] is False and x["new_risk_authorized"] is False for x in arc["history"]))
        check("CLOSED_COPY_UNCHANGED",digest(db.read_bytes())==DB_PIN and stat.S_IMODE(db.stat().st_mode)==0o600 and not any(Path(str(db)+s).exists() for s in ("-wal","-shm","-journal")))
        check("WHEEL_AND_TRANSFERRED_ARCHIVES_UNCHANGED",digest(wheel.read_bytes())==WHEEL_PIN[1] and pinned(a.c0_zip,C0)==c0 and pinned(a.c2_zip,C2)==c2)
        result={"status":"PASS_SCOPED_CROSS_HOST_ARTIFICIAL_READ_ONLY_RECOVERY","python":sys.version.split()[0],"checks":checks,"calls":receipts,"wheel_sha256":WHEEL_PIN[1],"receiver_sha256":DB_PIN,"identity":ident,"current_status":now,"history":arc,"elapsed_s":time.monotonic()-started,"rebuilds":0,"new_lifecycle_runs":0,"new_receiver_runs":0,"live_service":False,"actual_C5_feedback":"NOT_RUN","real_orders":0,"real_funds":False,"real_execution_authorized":False,"production_HA":"NOT_RUN"}
        save(root/"actual.json",enc(result));sys.stdout.buffer.write(enc(result));return 0
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
        reason=str(e)
        if not(reason.isascii() and reason.isupper() and len(reason)<=100 and all(x.isalnum() or x=="_" for x in reason)):reason="OFFLINE_RECOVERY_HOLD"
        result={"status":"HOLD_NO_MORE_ACTION","reason":reason,"checks":checks,"calls":receipts,"real_orders":0,"real_funds":False,"real_execution_authorized":False}
        if created and not (root/"actual.json").exists():save(root/"actual.json",enc(result))
        sys.stdout.buffer.write(enc(result));return 2
if __name__=="__main__":raise SystemExit(main())
