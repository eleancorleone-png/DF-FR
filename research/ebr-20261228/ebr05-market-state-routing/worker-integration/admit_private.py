"""Single private EBR05 fixed capture and captured-spec admission. No calculation/worker run."""
import argparse,hashlib,json,os,stat,sys
from pathlib import Path
from df_fr_runtime import ebr05_fixed as e,contract as c,task_store as ts,worker as w,registry as reg,batch_worker as bw
from df_fr_runtime.research_experiment import _verify_fixed_added_family
def need(ok,reason):
    if not ok:raise ValueError(reason)
def main(a):
    dest=Path(a.workdir).resolve()
    need(dest.is_dir() and stat.S_IMODE(dest.stat().st_mode)&0o077==0 and not any(dest.iterdir()),"PRIVATE_FRESH_WORKDIR")
    _verify_fixed_added_family("ebr05_fixed.py");e.verify_artifacts()
    from df_fr_runtime.ebr05_capture import private_capture
    panel_path=dest/"panel.private.json";receipt=private_capture(a.ff,a.feds,panel_path)
    need(receipt["status"]=="CAPTURED_PRIVATE_PANEL" and receipt["source_sha256"]==e.SOURCE and receipt["shared_labels"]==240 and receipt["science_main_runs"]==0,"CAPTURE_RECEIPT_SCOPE")
    need(panel_path.stat().st_size<=c.LIMIT_BYTES,"PANEL_LIMIT")
    raw=panel_path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==receipt["panel_sha256"] and len(raw)==receipt["panel_bytes"] and stat.S_IMODE(panel_path.stat().st_mode)==0o600,"CAPTURE_READBACK")
    panel=json.loads(raw);need(c.canonical(panel)==raw,"CAPTURE_CANONICAL")
    payload=e.capture_panel(panel);spec=c.parse(payload)
    need(type(spec) is e.Ebr05Spec and spec.panel_sha256==receipt["panel_sha256"] and len(payload)<=c.LIMIT_BYTES and bw.dependency(spec) is None,"SPEC_BINDING")
    db=dest/"tasks.private.sqlite";ts.init(db);w.init(db);reg.init(db)
    # Demonstrate generic admission remains forbidden using the one genuine captured payload.
    try:ts.submit(db,payload)
    except ts.TaskError as exc:need(str(exc)=="FIXED_EXPERIMENT_ADMISSION_REQUIRED","GENERIC_REFUSAL_REASON")
    else:raise ValueError("GENERIC_ADMISSION_UNEXPECTED")
    # Same real panel immutable spec, not an arbitrary caller path/module; private one tracked task.
    adm=ts.submit(db,payload,_captured_experiment=True)
    repeat=ts.submit(db,payload,_captured_experiment=True)
    need(adm["status"]=="ADMITTED" and adm["state"]=="PENDING" and repeat["status"]=="ALREADY_ADMITTED" and adm["task_key"]==repeat["task_key"] and adm["spec_sha256"]==spec.spec_sha256,"TASK_ADMISSION")
    with ts._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
    need(counts==[1,0,0,0],"PRE_MAIN_COUNTS")
    out={"status":"ONE_FIXED_EBR05_TASK_PENDING","capture":receipt,"admission":adm,"repeat":repeat,"spec_bytes":len(payload),"payload_sha256":hashlib.sha256(payload).hexdigest(),"dependency":"STDLIB","counts":counts,"science_main_runs":0,"real_orders":0}
    output=dest/"admission.json"
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as stream:stream.write(c.canonical(out));stream.flush();os.fsync(stream.fileno())
    print(json.dumps(out,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--ff",required=True);p.add_argument("--feds",required=True);p.add_argument("--workdir",required=True)
    try:main(p.parse_args())
    except Exception as exc:
        # No input rows, private paths or arbitrary parser error details in output.
        message=str(exc)
        print(json.dumps({"status":"HOLD","reason":message if message.isascii() and message.replace("_","").isalnum() and message.upper()==message else type(exc).__name__,"real_orders":0},sort_keys=True))
        sys.exit(2)
