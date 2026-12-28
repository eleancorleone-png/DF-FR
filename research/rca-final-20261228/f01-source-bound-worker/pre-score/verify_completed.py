"""Read-only completed F01 PIT25 receipt; never invoke primary calculation."""
import argparse,hashlib,json
from pathlib import Path
from df_fr_runtime import f01_transfer as E,contract as C,task_store as T,projection
def main(out):
    out=Path(out);db=out/"tasks.sqlite";sha=lambda b:hashlib.sha256(b).hexdigest();before=sha(db.read_bytes())
    raw=(out/"spec-private.json").read_bytes();s=C.parse(raw);assert type(s) is E.F01Spec and not s.fixture
    a=json.loads((out/"admission.json").read_bytes());k=a["admission"]["task_key"];assert a["spec_sha256"]==sha(raw) and k==T.task_key(s)
    def no_primary(*a,**kw):raise AssertionError("PRIMARY_REPLAY")
    E.actual=no_primary
    found=T.inspect(db,k);r=found["receipt"];assert found["state"]=="COMPLETED" and E.verified_receipt(s,r)
    assert E.metrics_equal(r["result"]["metrics"],E.PRIOR)
    with T._open(db,"ro") as con:
        counts=[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
        g=con.execute("SELECT generation,claim_state FROM fixture_worker_claims WHERE task_key=?",(k,)).fetchall()
    assert counts==[1,1,1,0] and g==[(1,"COMMITTED")]
    p=projection.project(db);d=p["research_task_details"];assert len(p["domains"])==7 and len(d)==1 and d[0]["classification"]==E.SCOPE and not d[0]["decision_eligible"] and not d[0]["esa_granted"] and not d[0]["result_summary"]["scientific_result"]
    assert sha(db.read_bytes())==before
    o={"status":"VERIFIED_F01_PIT25_ENGINEERING_REPLAY_ONLY","counts":counts,"generation":1,"db_sha256":before,"db_unchanged":True,"receipt":r,"prior_metrics_match":True,"independent_fraction_oracle_match":True,"projection":p,"new_scientific_result":False,"primary_replay":False,"real_orders":0}
    (out/"verify-receipt.json").write_bytes(C.canonical(o));print(json.dumps(o,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--workdir",required=True);main(p.parse_args().workdir)
