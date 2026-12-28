"""One privately captured F01 PIT25 pending task; no Worker/economic score."""
import argparse,hashlib,json,os
from pathlib import Path
from df_fr_runtime import f01_transfer as E,f01_capture as A,contract as C,task_store as T,worker as W,registry as R,batch_worker as B
def main(a):
    os.umask(0o077);out=Path(a.workdir);out.mkdir(mode=0o700,exist_ok=False)
    root=Path(a.f01_root)
    cap=A.capture_private(root/"spf.xlsx",root/"release-dates.txt",root/"actual/targets-private.json",root/"actual/aggregate.json",a.market,out/"capture")
    raw=(out/"capture"/"panel-private.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==cap["panel_sha256"]
    payload=E.capture(json.loads(raw));s=C.parse(payload)
    assert type(s) is E.F01Spec and not s.fixture and B.dependency(s) is None
    (out/"spec-private.json").write_bytes(payload)
    db=out/"tasks.sqlite";T.init(db);W.init(db);R.init(db)
    adm=T.submit(db,payload,_captured_experiment=True);dup=T.submit(db,payload,_captured_experiment=True)
    assert dup["status"]=="ALREADY_ADMITTED" and dup["task_key"]==adm["task_key"]
    with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
    assert counts==[1,0,0,0]
    o={"status":"F01_PIT25_PRIVATE_TASK_PENDING","capture":cap,"admission":adm,"duplicate":dup,"spec_bytes":len(payload),"spec_sha256":hashlib.sha256(payload).hexdigest(),"counts":counts,"new_scientific_scores":0}
    (out/"admission.json").write_bytes(C.canonical(o));print(json.dumps(o,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--f01-root",required=True);p.add_argument("--market",required=True);p.add_argument("--workdir",required=True);main(p.parse_args())
